/* Independent immutable C-locale profile. The actual retained Qt initLocale
 * calls setlocale(63, ""): category63 is observed LC_ALL, not a Linux enum.
 * _init_libc accepts only an empty guest environment, so "" selects C. No host
 * environment, locale data, CTYPE tables or unsupported locale is fabricated.
 * Other categories remain unsupported pending actual ABI evidence.
 * Public behavior: QNX6.6 setlocale reference, NULL queries / failure unchanged.
 */
static char ss_c_locale_name[]="C";
static char *ss_c_setlocale(int category,const char *name){unsigned n;
 if(category!=63){*__get_errno_ptr()=22;return 0;}
 if(!initialized||!environ||environ[0])fail("C locale requires explicit empty guest environment");
 if(!name)return ss_c_locale_name;
 for(n=0;n<64;n++){if(!ss_user_readable((u32)(name+n),1)){*__get_errno_ptr()=14;return 0;}if(!name[n])break;}
 if(n==64){*__get_errno_ptr()=22;return 0;}
 if(!n||(n==1&&name[0]=='C'))return ss_c_locale_name;
 *__get_errno_ptr()=48;return 0;
}
