/* Immutable identity assigned to this single-process reference namespace.
 * Not the Mac account or physical APIM. No set-ID/credential-changing calls
 * exist; real/effective identities are equal by construction. This never
 * grants filesystem, device, security or execution authority. */
#ifndef SS_COMPAT_FS
unsigned getuid(void){return 1;}
#endif
unsigned geteuid(void){return 1;}
unsigned getgid(void){return 1;}
unsigned getegid(void){return 1;}
/* This isolated process starts in the private namespace root. No chdir,
 * host path mapping or permission-changing operation is exposed. */
static char *ss_process_getcwd(char *buffer,size_t size){
 if(!buffer){if(!size)size=2;if(size<2){*__get_errno_ptr()=34;return 0;}buffer=malloc(size);if(!buffer){*__get_errno_ptr()=12;return 0;}}
 else{if(!size){*__get_errno_ptr()=22;return 0;}if(size<2){*__get_errno_ptr()=34;return 0;}if(!ss_user_writable((u32)buffer,2)){*__get_errno_ptr()=14;return 0;}}
 buffer[0]='/';buffer[1]=0;return buffer;
}
/* No native stat structure layout is asserted. The actual first Qt request
 * has an empty pathname: POSIX ENOENT is determinable without touching output.
 * Every nonempty request explicitly returns ENOSYS, never fabricated file data.
 */
static int ss_process_stat64(const char *path,void *out){static unsigned refusals;(void)out;
 if(!path||!ss_user_readable((u32)path,1)){*__get_errno_ptr()=14;return -1;}
 if(!*path){*__get_errno_ptr()=2;return -1;}
 if(refusals++<16)text("SS_NATIVE_STAT64_UNAVAILABLE_ENOSYS\n");*__get_errno_ptr()=89;return -1;
}
/* Explicit native filesystem service refusal. Do not conflate native flags
 * with the private littlefs ABI or invent missing-file/permission outcomes. */
static int ss_process_open64(const char *path,int flags,...){(void)path;(void)flags;static unsigned refusals;
 if(refusals++<16)text("SS_NATIVE_OPEN64_UNAVAILABLE_ENOSYS\n");*__get_errno_ptr()=89;return -1;
}
/* Actual retained QThread::idealThreadCount calls sysconf(91). Matching
 * public Qt source identifies _SC_NPROCESSORS_ONLN. This machine launches with
 * exactly one virtual CPU; never the physical Mac/APIM processor count. */
static long ss_process_sysconf(int name){if(name==91)return 1;
#ifdef SS_COMPAT_ANON_MAPS
 /* Actual original WTF::pageSize requests native query11. Matching public
  * PageBlock.cpp identifies _SC_PAGESIZE. Our real small pages are4096 bytes. */
 if(name==11)return 4096;
#endif
#ifdef SS_COMPAT_QML_API
 printf("SS_UNSUPPORTED_NATIVE_SYSCONF:%d\n",name);fail("native sysconf query unsupported");
#endif
 *__get_errno_ptr()=22;return -1;}

#if defined(SS_COMPAT_QTGUI_APPLICATION) || defined(SS_COMPAT_QML_API)
/* Native open has the same explicitly unavailable filesystem as open64. No
 * guessed flags, fake descriptor, host file access or fabricated ENOENT. */
static int ss_process_open(const char *path,int flags,...){(void)path;(void)flags;static unsigned refusals;if(refusals++<8)text("SS_NATIVE_OPEN_UNAVAILABLE_ENOSYS\n");*__get_errno_ptr()=89;return -1;}
/* Native path resolution is unavailable; never invent a canonical existing
 * host/APIM path. Original Qt may handle the explicit failure. */
static char *ss_process_realpath(const char *path,char *out){(void)path;(void)out;static unsigned refusals;
 if(refusals++<16)text("SS_NATIVE_REALPATH_UNAVAILABLE_ENOSYS\n");*__get_errno_ptr()=89;return 0;
}
#endif
