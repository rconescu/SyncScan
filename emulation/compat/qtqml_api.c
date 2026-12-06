/* Owned public-ABI caller of reviewed original QtQml, not a Ford program.
 * No vendor SDK headers or network request, file import or external script. */
static void ss_qtqml_apis(void){
 void (*app_construct)(void *,int *,char **,int)=(void *)exported("_ZN16QCoreApplicationC1ERiPPci");
 void (*app_destroy)(void *)=(void *)exported("_ZN16QCoreApplicationD1Ev");
 void (*engine_construct)(void *,void *)=(void *)exported("_ZN10QQmlEngineC1EP7QObject");
 void (*engine_destroy)(void *)=(void *)exported("_ZN10QQmlEngineD1Ev");
 void *app=calloc(1,2048),*engine=calloc(1,4096);char name[]="SyncScan-original-QML-engine-lab";char *argv[]={name,0};int argc=1;unsigned i;
 if(!app||!engine)fail("Original QML caller storage");memset((char *)engine+2048,0x6d,2048);
 text("SS_ORIGINAL_QML_CORE_APPLICATION_ENTER\n");app_construct(app,&argc,argv,0x050603);
 text("SS_ORIGINAL_QQMLENGINE_CONSTRUCTOR_ENTER\n");engine_construct(engine,0);text("SS_ORIGINAL_QQMLENGINE_CONSTRUCTOR_RETURN\n");
 for(i=2048;i<4096;i++)if(((unsigned char *)engine)[i]!=0x6d)fail("Original QML engine opaque bound");
 engine_destroy(engine);free(engine);app_destroy(app);free(app);
 text("SS_ORIGINAL_QQMLENGINE_CONSTRUCT_DESTROY_PASS\n");
}
