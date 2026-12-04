//! Inert IFS inspection. Never recreates firmware paths, links, devices or modes.
use std::{fs, io::Write, os::unix::fs::OpenOptionsExt, path::Path};
use qnx_ifs::{Image, Limits};
use serde_json::json;
fn run() -> Result<(), Box<dyn std::error::Error>> {
    let args: Vec<_> = std::env::args_os().collect();
    if args.len()!=3 {return Err("usage: ifs-inspector INPUT NEW_OUTPUT_DIRECTORY".into())}
    let input=Path::new(&args[1]);let out=Path::new(&args[2]);
    let info=fs::symlink_metadata(input)?;
    if !info.is_file() || info.len()>128*1024*1024 {return Err("bounded regular image required".into())}
    let data=fs::read(input)?;let image=Image::parse_with_limits(&data, &Limits::default().with_max_decompressed(256*1024*1024).with_max_entries(8192).with_max_mountpoint_len(4096))?;
    if image.entries.len()>8192 || image.filesystem.len()>256*1024*1024 {return Err("image bounds".into())}
    fs::create_dir(out)?;
    let mut entries=Vec::new();let mut expanded=0usize;
    for (i,entry) in image.entries.iter().enumerate() {
        if entry.path.len()>4096 {return Err("entry path limit".into())}
        let bytes=image.file_bytes(entry);
        let mut stored=None;
        if let Some(b)=bytes {
            if b.starts_with(b"\x7fELF") {
                if b.len()>64*1024*1024 {return Err("object size limit".into())}
                expanded+=b.len();if expanded>256*1024*1024 {return Err("output budget".into())}
                let name=format!("{i}.elf");
                let mut file=fs::OpenOptions::new().write(true).create_new(true).mode(0o600).open(out.join(&name))?;
                file.write_all(b)?;file.sync_all()?;stored=Some(name);
            }
        }
        entries.push(json!({"path":entry.path,"bytes":bytes.map(|b|b.len()),"elf":stored}));
    }
    let checks=image.image_checksum().map(|v|json!({"stored":v.stored,"computed":v.computed,"valid":v.valid()}));
    let result=json!({"parser":"qnx-ifs 0.2.0","header_offset":image.header_offset,"startup_offset":image.startup_offset,"mountpoint":image.image_header.mountpoint,"checksum":checks,"entries":entries,"omitted_dirents":image.omitted_dirents.len(),"executed":false});
    let mut file=fs::OpenOptions::new().write(true).create_new(true).mode(0o600).open(out.join("inventory.json"))?;
    file.write_all(serde_json::to_string_pretty(&result)?.as_bytes())?;file.sync_all()?; Ok(())
}
fn main(){if let Err(error)=run(){eprintln!("IFS inspection stopped: {error}");std::process::exit(1)}}
