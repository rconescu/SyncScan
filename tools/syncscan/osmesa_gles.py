"""Narrow MIT OSMesa adapter exposing Mesa's existing GLES2 context profile.
No shader/compiler implementation, proprietary source or conformance claim.
The exact original file is pinned; copyright and notice remain unchanged.
"""
import hashlib
ORIGINAL='de1ea1fa9468c4d9e0da8b47f33be35820249a5f5723875ffd40f9043503fc96'
PROFILE=0x5353

def transform(raw):
 if hashlib.sha256(raw).hexdigest()!=ORIGINAL:raise ValueError('Unreviewed OSMesa frontend')
 source=raw.decode();changes={
 '             profile != OSMESA_COMPAT_PROFILE)':'             profile != OSMESA_COMPAT_PROFILE && profile != 0x5353)',
 '   attribs.profile = (profile == OSMESA_CORE_PROFILE)\n      ? API_OPENGL_CORE : API_OPENGL_COMPAT;':'   /* SyncScan private profile selects existing Mesa GLES2 implementation. */\n   attribs.profile = profile == 0x5353 ? API_OPENGLES2 :\n      (profile == OSMESA_CORE_PROFILE ? API_OPENGL_CORE : API_OPENGL_COMPAT);'}
 for old,new in changes.items():
  if source.count(old)!=1:raise ValueError('Unexpected pinned OSMesa structure')
  source=source.replace(old,new)
 return ('/* ALTERED: own optional GLES2 profile; upstream notices preserved. */\n'+source).encode()
