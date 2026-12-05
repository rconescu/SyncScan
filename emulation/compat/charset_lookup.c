/* Independent, explicitly partial ICU public converter-alias API.
 * Only UTF-8 aliases under MIME/IANA. Unknown names/standards return NULL with
 * U_UNSUPPORTED_ERROR16, incoming failures remain unchanged. No converter
 * handle, character conversion, data files or arbitrary success is invented.
 * Unicode ICU public ucnv_getStandardName() reference and IANA UTF-8 name.
 */
static int ss_charset_equal(const char *s,const char *expected){unsigned i=0,j=0,c;
 if(!s)return 0;
 while(i<64){if(!ss_user_readable((u32)(s+i),1))return 0;c=(unsigned char)s[i++];
  if(c=='-'||c=='_'||c==' ')continue;if(c>='a'&&c<='z')c-=32;
  if(c!=(unsigned char)expected[j++])return 0;if(!c)return 1;
 }return 0;
}
static const char *ss_charset_standard_name(const char *name,const char *standard,int *error){
 if(!error||((u32)error&3)||!ss_user_writable((u32)error,4))fail("charset error pointer");
 if(*error>0)return 0;
 if(!ss_charset_equal(name,"UTF8")||(!ss_charset_equal(standard,"MIME")&&!ss_charset_equal(standard,"IANA"))){*error=16;return 0;}
 return "UTF-8";
}
