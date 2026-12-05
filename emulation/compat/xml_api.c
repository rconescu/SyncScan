/* Own bounded caller of separately reviewed retained libxml2 memory APIs.
 * No module constructors, external file/network callbacks or factory HMI startup.
 * Declares public function signatures only, no proprietary SDK/header code. */
#ifdef SS_COMPAT_LIBXML_PARSER
static unsigned ss_xml_errors;
static void ss_xml_error(void *context,const char *format,...){char out[256];va_list args;int n;(void)context;
 if(++ss_xml_errors>64)fail("component error callback budget");va_start(args,format);n=vsnprintf(out,sizeof(out),format,args);va_end(args);if(n<0)fail("component error callback format");
 if(ss_xml_errors<=4){text("SS_COMPONENT_XML_ERROR:");text(out);text("\n");}
}
static unsigned ss_xml_live_bytes(void){Block *b;unsigned bytes=0;for(b=blocks;b;b=b->next)if(!b->free)bytes+=b->size;return bytes;}
#endif
static void ss_xml_memory_apis(void){
 int (*compare)(const unsigned char *,const unsigned char *)=(void *)exported("xmlStrcmp");
 int (*length)(const unsigned char *)=(void *)exported("xmlStrlen");
 int (*casecmp_)(const unsigned char *,const unsigned char *)=(void *)exported("xmlStrcasecmp");
 const unsigned char *(*find)(const unsigned char *,const unsigned char *)=(void *)exported("xmlStrcasestr");
 int (*valid)(const unsigned char *)=(void *)exported("xmlCheckUTF8");
 int (*characters)(const unsigned char *)=(void *)exported("xmlUTF8Strlen");
 unsigned char *(*duplicate)(const unsigned char *)=(void *)exported("xmlStrdup");
 const unsigned char input[]={99,97,102,0xc3,0xa9,0},invalid[]={0xc2,0x20,0};
 const unsigned char haystack[]="Native SYNC dependency";unsigned char *copy;
 char *argv[]={"component-memory-test",0},*env[]={0};u32 aux[]={0,0};
 _init_libc(1,argv,env,aux,0);text("SS_RETAINED_LIBXML2_MEMORY_API_ENTER\n");
 if(compare(input,input)||compare((void *)"A",(void *)"B")>=0||compare(0,input)>=0||length(input)!=5)fail("libxml2 string comparison");
 if(casecmp_((void *)"SyncScan",(void *)"sYNcsCAN")||find(haystack,(void *)"sync")!=haystack+7)fail("libxml2 case search");
 if(!valid(input)||valid(invalid)||characters(input)!=4)fail("libxml2 actual UTF8 validation");
 copy=duplicate(input);if(!copy||copy==input||memcmp(copy,input,sizeof(input)))fail("libxml2 actual allocation/copy");free(copy);
 text("SS_ACTUAL_RETAINED_LIBXML2_UTF8_MEMORY_APIS_PASS\n");
#ifdef SS_COMPAT_LIBXML_PARSER
 {void *(*parse)(const char *,int,const char *,const char *,int)=(void *)exported("xmlReadMemory");
  void *(*root)(void *)=(void *)exported("xmlDocGetRootElement");
  unsigned char *(*content)(void *)=(void *)exported("xmlNodeGetContent");
  void (*destroy)(void *)=(void *)exported("xmlFreeDoc"),(*cleanup)(void)=(void *)exported("xmlCleanupParser");
  void (*set_error)(void *,void (*)(void *,const char *,...))=(void *)exported("xmlSetGenericErrorFunc");
  const char document[]="<radio version='23188'><name>SyncScan &amp; caf\xc3\xa9</name></radio>";void *doc,*node;unsigned char *value;unsigned i,before=ss_xml_live_bytes();
  set_error(0,ss_xml_error);
  for(i=0;i<12;i++){doc=parse(document,sizeof(document)-1,0,"UTF-8",2048);if(!doc)fail("actual libxml2 parse");node=root(doc);if(!node)fail("actual libxml2 root");value=content(node);if(!value||strcmp((char *)value,"SyncScan & caf\xc3\xa9"))fail("actual libxml2 decoded content");free(value);destroy(doc);}
  {const char invalid[]="<radio><a></radio>";doc=parse(invalid,sizeof(invalid)-1,0,"UTF-8",2048);if(doc||!ss_xml_errors)fail("actual malformed XML refusal");}
  /* A failed parse must not poison the next actual parser context. */
  doc=parse(document,sizeof(document)-1,0,"UTF-8",2048);if(!doc)fail("actual parser recovery");destroy(doc);
  cleanup();printf("SS_COMPONENT_XML_LIVE_BYTES_BEFORE:%u AFTER:%u ERRORS:%u\n",before,ss_xml_live_bytes(),ss_xml_errors);
  if(ss_xml_live_bytes()!=before)fail("component parser allocation reclamation");
  text("SS_ACTUAL_RETAINED_LIBXML2_MEMORY_PARSE_TREE_ENTITY_UTF8_CLEANUP_PASS\n");}
#endif
 exit(0);
}
