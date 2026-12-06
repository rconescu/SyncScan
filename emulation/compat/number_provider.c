/* Real free newlib conversion; no guessed numeric result or end pointer. */
static double ss_native_strtod(const char *source,char **end){unsigned length;char *actual_end=0;int error=0;double result;uintptr_t address;
 double (*convert)(const char *,char **,int *);uintptr_t entry=module_symbol("ss_free_strtod");
 if(!entry)fail("reviewed free numeric provider absent");convert=(void *)entry;
 if(!source||(end&&(((u32)end&3)||!ss_user_writable((u32)end,4)))){service_fail(14);return 0;}
 for(length=0;length<4096;length++){if(!ss_user_readable((u32)(source+length),1)){service_fail(14);return 0;}if(!source[length])break;}
 if(length==4096){service_fail(79);return 0;}
 result=convert(source,&actual_end,&error);address=(uintptr_t)actual_end;
 if(address<(uintptr_t)source||address-(uintptr_t)source>length)fail("free numeric end pointer outside input");
 if(error){if(error!=34&&error!=12&&error!=22)fail("unqualified free numeric error mapping");*__get_errno_ptr()=error;}
 if(end)*end=actual_end;return result;
}
