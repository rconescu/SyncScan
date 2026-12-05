/* Owned caller of selected original LGPL QtGui software-image APIs.
 * No native GUI platform, Ford HMI or QNX claim. Original module lifecycle is
 * separately selected and observed, never synthesized.
 * Conservative opaque storage, independent public ABI, actual original fill.
 */
static void ss_qtgui_apis(void){
 void (*construct)(void *,int,int,int)=(void *)exported("_ZN6QImageC1EiiNS_6FormatE");
 void (*destroy)(void *)=(void *)exported("_ZN6QImageD1Ev");
 void (*fill)(void *,unsigned)=(void *)exported("_ZN6QImage4fillEj");
 int (*width)(const void *)=(void *)exported("_ZNK6QImage5widthEv");
 int (*height)(const void *)=(void *)exported("_ZNK6QImage6heightEv");
 int (*stride)(const void *)=(void *)exported("_ZNK6QImage12bytesPerLineEv");
 unsigned (*pixel)(const void *,int,int)=(void *)exported("_ZNK6QImage5pixelEii");
 const unsigned *(*bits)(const void *)=(void *)exported("_ZNK6QImage9constBitsEv");
 void *image=calloc(1,256);const unsigned *data;unsigned i,baseline=ss_qt_live_bytes(),live;
 if(!image)fail("QtGui image opaque storage");memset((char *)image+128,0x5a,128);
 text("SS_ORIGINAL_QTGUI_IMAGE_CONSTRUCTOR_ENTER\n");construct(image,800,480,4);
 if(width(image)!=800||height(image)!=480||stride(image)!=3200)fail("QtGui actual image dimensions");
 for(i=128;i<256;i++)if(((unsigned char *)image)[i]!=0x5a)fail("QtGui object storage bound");
 fill(image,0xff3a6bc7u);data=bits(image);if(!data)fail("QtGui actual image data");
 for(i=0;i<800u*480u;i++)if(data[i]!=0xff3a6bc7u)fail("QtGui actual software fill pixels");
 if(pixel(image,0,0)!=0xff3a6bc7u||pixel(image,799,479)!=0xff3a6bc7u)fail("QtGui original pixel accessor");
 destroy(image);live=ss_qt_live_bytes();if(live!=baseline)fail("QtGui pixel allocation reclamation");free(image);
 text("SS_ORIGINAL_QTGUI_800X480_SOFTWARE_IMAGE_FILL_PIXEL_READ_RECLAIM_PASS\n");
#ifdef SS_COMPAT_QTGUI_APPLICATION
 {void (*app_construct)(void *,int *,char **,int)=(void *)exported("_ZN15QGuiApplicationC1ERiPPci");
 void (*app_destroy)(void *)=(void *)exported("_ZN15QGuiApplicationD1Ev");
#ifdef SS_COMPAT_QT_QNX_PLUGIN
 struct ss_static_plugin {void *(*instance)(void);const char *(*metadata)(void);};
 void (*register_plugin)(struct ss_static_plugin)=(void *)exported("_Z29qRegisterStaticPluginFunction13QStaticPlugin");
 struct ss_static_plugin plugin={(void *)exported("qt_plugin_instance"),(void *)exported("qt_plugin_query_metadata")};
 text("SS_ORIGINAL_QT_QNX_STATIC_PLUGIN_REGISTER_ENTER\n");register_plugin(plugin);text("SS_ORIGINAL_QT_QNX_STATIC_PLUGIN_REGISTER_RETURN\n");
#endif
 char name[]="SyncScan-original-Qt-platform-lab",flag[]="-platform",platform[]="qnx";char *argv[]={name,flag,platform,0};int argc=3;void *app=calloc(1,2048);
 if(!app)fail("QtGui application opaque storage");text("SS_ORIGINAL_QGUIAPPLICATION_CONSTRUCTOR_ENTER\n");app_construct(app,&argc,argv,0x050603);
 text("SS_ORIGINAL_QGUIAPPLICATION_CONSTRUCTOR_RETURN\n");
#ifdef SS_COMPAT_QTGUI_WINDOW
 {void (*window_construct)(void *,void *)=(void *)exported("_ZN7QWindowC1EPS_");
 void (*window_resize)(void *,int,int)=(void *)exported("_ZN7QWindow6resizeEii");
 void (*window_show)(void *)=(void *)exported("_ZN7QWindow4showEv");
 void (*window_destroy)(void *)=(void *)exported("_ZN7QWindowD1Ev");
 void *window=calloc(1,2048);unsigned n;if(!window)fail("Qt window opaque storage");memset((char *)window+1024,0x6b,1024);
 text("SS_ORIGINAL_QWINDOW_CONSTRUCTOR_ENTER\n");window_construct(window,0);window_resize(window,800,480);
 text("SS_ORIGINAL_QWINDOW_SHOW_ENTER\n");window_show(window);text("SS_ORIGINAL_QWINDOW_SHOW_RETURN\n");
 for(n=1024;n<2048;n++)if(((unsigned char *)window)[n]!=0x6b)fail("Qt window object bound");
 window_destroy(window);free(window);text("SS_ORIGINAL_QWINDOW_CONSTRUCT_SHOW_DESTROY_PASS\n");}
#endif
 app_destroy(app);free(app);
 text("SS_ORIGINAL_QGUIAPPLICATION_CONSTRUCT_DESTROY_PASS\n");}
#endif
}
