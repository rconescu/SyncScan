/* Independent unbuffered standard-output handles. No native FILE layout,
 * file opening, host paths or proprietary stdio code. The handle addresses are
 * deliberately unmapped: direct FILE-field access still faults observably.
 * Only the existing formatter's bounded, checked subset is exposed.
 */
#define SS_NATIVE_STDOUT ((void *)0x60010000u)
#define SS_NATIVE_STDERR ((void *)0x60011000u)
static uintptr_t module_symbol(const char *);
static int ss_console_string(const char *p,unsigned limit,unsigned *length){unsigned i;
 if(!p)return service_fail(14);
 for(i=0;i<limit;i++){if(!ss_user_readable((u32)(p+i),1))return service_fail(14);if(!p[i]){*length=i;return 0;}}
 return service_fail(79);
}
static int ss_native_fprintf(void *stream,const char *format,...){
 char bytes[2048];unsigned length,i=0;int count,fd,error=0;va_list args,check;
 int (*format_values)(char *,unsigned,const char *,va_list,int *);
 if(stream==SS_NATIVE_STDOUT)fd=1;else if(stream==SS_NATIVE_STDERR)fd=2;else return service_fail(9);
 if(ss_console_string(format,1024,&length))return -1;
 va_start(args,format);va_copy(check,args);
 while(i<length){unsigned width=0,wide=0,precision=6;if(format[i++]!='%')continue;
  if(format[i]=='0')i++;
  while(format[i]>='0'&&format[i]<='9'){width=width*10+(format[i++]-'0');if(width>64)goto unsupported;}
  if(format[i]=='.'){i++;precision=0;while(format[i]>='0'&&format[i]<='9'){precision=precision*10+(format[i++]-'0');if(precision>6)goto unsupported;}}
  while(format[i]=='l'){i++;wide++;if(wide>2)goto unsupported;}
  switch(format[i++]){
   case 's':{const char *p=va_arg(check,const char *);unsigned n;if(wide)goto unsupported;if(p&&ss_console_string(p,4096,&n)){va_end(check);va_end(args);return -1;}break;}
   case 'c':if(wide)goto unsupported;(void)va_arg(check,int);break;
   case '%':if(wide)goto unsupported;break;
   case 'd':case 'i':if(wide==2)(void)va_arg(check,long long);else if(wide)(void)va_arg(check,long);else (void)va_arg(check,int);break;
   case 'u':case 'x':case 'X':if(wide==2)(void)va_arg(check,unsigned long long);else if(wide)(void)va_arg(check,unsigned long);else (void)va_arg(check,unsigned);break;
   case 'f':{union{double d;uint64_t bits;} v;if(wide)goto unsupported;v.d=va_arg(check,double);if(((v.bits>>52)&2047)==2047||v.d>1000000000.0||v.d< -1000000000.0)goto unsupported;break;}
   default:goto unsupported;
  }
 }
 va_end(check);format_values=(void *)module_symbol("ss_free_console_format");if(!format_values)fail("Reviewed free console formatter absent");
 count=format_values(bytes,sizeof(bytes),format,args,&error);va_end(args);
 /* Only the confirmed shared ENOMEM/EINVAL values cross unchanged. Other
  * newlib errors have different native numbers and remain unqualified. */
 if(error){if(error!=12&&error!=22)fail("Unqualified free console error mapping");return service_fail(error);}
 if(count<0)return count;if(count>=(int)sizeof(bytes))return service_fail(79);
 return (int)write(fd,bytes,(size_t)count);
 unsupported:va_end(check);va_end(args);text("SS_NATIVE_CONSOLE_UNSUPPORTED_FORMAT\n");return service_fail(48);
}
static int ss_native_fflush(void *stream){
 if(stream&&stream!=SS_NATIVE_STDOUT&&stream!=SS_NATIVE_STDERR)return service_fail(9);
 /* write() completes each UART byte synchronously; there is no pending FILE
  * buffer or disk flush. The barrier completes these actual device writes. */
 __asm__ volatile("dsb sy":::"memory");return 0;
}
static void ss_native_console_probe(void){unsigned unchanged=0x37aaff11;char huge[4096];int n;
 char string_format[]="%s",write_format[]="%n",bad[]="bad",values[]="%s %d %u %x %.2f%%\n",label[]="SS_NATIVE_CONSOLE_VALUES";
 /* The caller's actual process stack is accessible. Runtime kernel literals
  * are deliberately excluded from the process-pointer allowlist. */
 if(ss_native_fprintf((void *)3,bad)!=-1||*__get_errno_ptr()!=9)fail("Native console unknown handle");
 if(ss_native_fprintf(SS_NATIVE_STDERR,(void *)0x60000000)!=-1||*__get_errno_ptr()!=14)fail("Native console invalid format");
 if(ss_native_fprintf(SS_NATIVE_STDERR,string_format,(void *)0x60000000)!=-1||*__get_errno_ptr()!=14)fail("Native console invalid argument");
 if(ss_native_fprintf(SS_NATIVE_STDERR,write_format,&unchanged)!=-1||unchanged!=0x37aaff11||*__get_errno_ptr()!=48)fail("Native console write format");
 memset(huge,'x',sizeof(huge));if(ss_native_fprintf(SS_NATIVE_STDERR,string_format,huge)!=-1||*__get_errno_ptr()!=79)fail("Native console unbounded string");
 huge[3000]=0;if(ss_native_fprintf(SS_NATIVE_STDERR,string_format,huge)!=-1||*__get_errno_ptr()!=79)fail("Native console output bound");
 if(ss_native_fflush((void *)3)!=-1||*__get_errno_ptr()!=9||ss_native_fflush(0))fail("Native console flush handle");
 n=ss_native_fprintf(SS_NATIVE_STDOUT,values,label,-7,42u,0xabu,3.5);
 if(n!=40||ss_native_fflush(SS_NATIVE_STDOUT)||ss_native_fflush(SS_NATIVE_STDERR))fail("Native console actual formatting");
 text("SS_NATIVE_CONSOLE_BOUNDS_VALUES_HANDLES_PASS\n");
}
