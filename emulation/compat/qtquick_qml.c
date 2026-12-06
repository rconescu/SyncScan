/* Owned caller of the exact original Qt5.6.3 QML compiler and object factory.
 * Registration uses the same original function as the reviewed LGPL Quick2
 * plugin. No invented plugin discovery, filesystem result or factory QML. */
static void *ss_quick_qml_engine;
static unsigned ss_quick_qml_maps_before;
static void ss_quick_qml_error(void *component){
 void (*error_string)(void *,const void *)=(void *)exported("_ZNK13QQmlComponent11errorStringEv");
 const unsigned short *(*utf16)(const void *)=(void *)exported("_ZNK7QString5utf16Ev");
 void (*clear)(void *)=(void *)exported("_ZN7QString5clearEv");struct ss_qt_string message={0};unsigned i,n;
 error_string(&message,component);if(!message.data)fail("Original QML missing error string");
 n=((struct ss_qt_array *)message.data)->size;if(!n)fail("Original QML empty error string");if(n>256)n=256;text("SS_ORIGINAL_QML_COMPONENT_ERROR:");
 {const unsigned short *p=utf16(&message);for(i=0;i<n;i++)uart_byte(p[i]<128?(unsigned char)p[i]:'?');}text("\n");clear(&message);
}
static void *ss_quick_qml_create(void *parent){
 ss_native_rounding_probe();
 ss_native_upper_probe();
#ifdef SS_COMPAT_QUICK_CLIP
 ss_native_trig_probe();
#endif
 void (*define_module)(void)=(void *)exported("_ZN18QQmlQtQuick2Module12defineModuleEv");
 void (*engine_construct)(void *,void *)=(void *)exported("_ZN10QQmlEngineC1EP7QObject");
 void (*clear_cache)(void *)=(void *)exported("_ZN10QQmlEngine19clearComponentCacheEv");
 void (*component_construct)(void *,void *,void *)=(void *)exported("_ZN13QQmlComponentC1EP10QQmlEngineP7QObject");
 void (*component_destroy)(void *)=(void *)exported("_ZN13QQmlComponentD1Ev");
 void (*bytes_construct)(void *,const char *,int)=(void *)exported("_ZN10QByteArrayC1EPKci");
 void (*bytes_clear)(void *)=(void *)exported("_ZN10QByteArray5clearEv");
 void (*url_construct)(void *)=(void *)exported("_ZN4QUrlC1Ev");
 void (*url_destroy)(void *)=(void *)exported("_ZN4QUrlD1Ev");
 void (*set_data)(void *,const void *,const void *)=(void *)exported("_ZN13QQmlComponent7setDataERK10QByteArrayRK4QUrl");
 int (*status)(const void *)=(void *)exported("_ZNK13QQmlComponent6statusEv");
 void *(*create)(void *,void *)=(void *)exported("_ZN13QQmlComponent6createEP11QQmlContext");
 void *(*cast)(const void *,void *)=(void *)exported("_ZNK11QMetaObject4castEP7QObject");
 void (*set_parent)(void *,void *)=(void *)exported("_ZN10QQuickItem13setParentItemEPS_");
 void (*process)(unsigned)=(void *)exported("_ZN16QCoreApplication13processEventsE6QFlagsIN10QEventLoop17ProcessEventsFlagEE");
#ifdef SS_COMPAT_QUICK_CLIP
#ifdef SS_COMPAT_QUICK_WIDE_CLIP
 const char source[]="import QtQuick 2.0\nItem { width:800; height:480; Item { x:160; y:96; width:400; height:240; transformOrigin:Item.TopLeft; rotation:36.86989764584402; clip:true; Rectangle { x:-400; y:-400; width:1200; height:1200; color:'#80a040' } } }";
#else
 /* Separate stencil qualification from the retained wide-quad shared-edge
  * failure. This content still exceeds all four clip edges; no-stencil output
  * cannot pass the same strict polygon oracle. The wide case remains runnable. */
 const char source[]="import QtQuick 2.0\nItem { width:800; height:480; Item { x:160; y:96; width:400; height:240; transformOrigin:Item.TopLeft; rotation:36.86989764584402; clip:true; Rectangle { x:-1; y:-2; width:402; height:244; color:'#80a040' } } }";
#endif
#else
 const char source[]="import QtQuick 2.0\nRectangle { property int answer: 6*7; x:100+60; y:96; width:answer*8-16; height:192; color:'#80a040' }";
#endif
 const char invalid[]="import QtQuick 2.0\nRectangle { broken syntax }";
 void *component=calloc(1,2048),*url=calloc(1,128),*object,*item;struct ss_qt_string bytes={0};uint64_t deadline;
 if(ss_quick_qml_engine||!component||!url)fail("Original QML component storage/state");
 ss_quick_qml_maps_before=ss_map_live;ss_quick_qml_engine=calloc(1,4096);if(!ss_quick_qml_engine)fail("Original QML engine allocation");
 text("SS_ORIGINAL_QUICK_QML_DEFINE_MODULE_ENTER\n");define_module();text("SS_ORIGINAL_QUICK_QML_DEFINE_MODULE_RETURN\n");
 engine_construct(ss_quick_qml_engine,0);component_construct(component,ss_quick_qml_engine,0);
 url_construct(url);
 {struct ss_qt_string bad_bytes={0};bytes_construct(&bad_bytes,invalid,sizeof(invalid)-1);set_data(component,&bad_bytes,url);
 deadline=ss_compat_milliseconds()+2000;while(status(component)==2&&ss_compat_milliseconds()<deadline){process(0);sched_yield();}
 if(status(component)!=3)fail("Original QML malformed source did not fail");ss_quick_qml_error(component);bytes_clear(&bad_bytes);
 text("SS_ORIGINAL_QUICK_QML_SYNTAX_ERROR_PASS\n");}
 /* The same empty source URL is cached by the original type loader. Release
  * the failed component and use the documented reload operation; no objects
  * have been instantiated, so no existing bindings can be invalidated. */
 component_destroy(component);clear_cache(ss_quick_qml_engine);memset(component,0,2048);component_construct(component,ss_quick_qml_engine,0);
 bytes_construct(&bytes,source,sizeof(source)-1);
 text("SS_ORIGINAL_QUICK_QML_SET_DATA_ENTER\n");set_data(component,&bytes,url);text("SS_ORIGINAL_QUICK_QML_SET_DATA_RETURN\n");
 deadline=ss_compat_milliseconds()+2000;while(status(component)==2&&ss_compat_milliseconds()<deadline){process(0);sched_yield();}
 if(status(component)!=1){ss_quick_qml_error(component);fail("Original QML component not ready");}
 object=create(component,0);if(!object){ss_quick_qml_error(component);fail("Original QML object creation");}
 item=cast((void *)exported("_ZN10QQuickItem16staticMetaObjectE"),object);if(!item)fail("Original QML object is not Quick item");set_parent(item,parent);
 url_destroy(url);bytes_clear(&bytes);component_destroy(component);free(url);free(component);
 text("SS_ORIGINAL_QUICK_QML_COMPILED_OBJECT_CREATED_PASS\n");return item;
}
static void ss_quick_qml_destroy(void *item){
 void (*delete_later)(void *)=(void *)exported("_ZN7QObject11deleteLaterEv");
 void (*send_posted)(void *,int)=(void *)exported("_ZN16QCoreApplication16sendPostedEventsEP7QObjecti");
 void (*engine_destroy)(void *)=(void *)exported("_ZN10QQmlEngineD1Ev");
 void (*undefine_module)(void)=(void *)exported("_ZN18QQmlQtQuick2Module14undefineModuleEv");
 /* Original deferred-delete dispatch invokes the real dynamic destructor,
  * including QQmlElement's teardown; never substitute a base destructor. */
 delete_later(item);send_posted(0,52);engine_destroy(ss_quick_qml_engine);free(ss_quick_qml_engine);ss_quick_qml_engine=0;undefine_module();
 if(ss_map_live!=ss_quick_qml_maps_before)fail("Original Quick QML mapping reclamation");
 printf("SS_ORIGINAL_QUICK_QML_MAPPED_PAGES_BEFORE:%u AFTER:%u PEAK:%u\n",ss_quick_qml_maps_before,ss_map_live,ss_map_peak);
 text("SS_ORIGINAL_QUICK_QML_OBJECT_ENGINE_MODULE_CLEANUP_PASS\n");
}
