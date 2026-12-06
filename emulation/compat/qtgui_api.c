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
#ifdef SS_COMPAT_QTGUI_PAINT
 {void (*backing_construct)(void *,void *)=(void *)exported("_ZN13QBackingStoreC1EP7QWindow");
 void (*backing_destroy)(void *)=(void *)exported("_ZN13QBackingStoreD1Ev");
 void (*backing_resize)(void *,const void *)=(void *)exported("_ZN13QBackingStore6resizeERK5QSize");
 void (*region_construct)(void *,int,int,int,int,int)=(void *)exported("_ZN7QRegionC1EiiiiNS_10RegionTypeE");
 void (*region_destroy)(void *)=(void *)exported("_ZN7QRegionD1Ev");
 void (*begin)(void *,const void *)=(void *)exported("_ZN13QBackingStore10beginPaintERK7QRegion");
 void *(*paint_device)(void *)=(void *)exported("_ZN13QBackingStore11paintDeviceEv");
 void (*end_paint)(void *)=(void *)exported("_ZN13QBackingStore8endPaintEv");
 void (*flush)(void *,const void *,void *,const void *)=(void *)exported("_ZN13QBackingStore5flushERK7QRegionP7QWindowRK6QPoint");
 void (*painter_construct)(void *,void *)=(void *)exported("_ZN8QPainterC1EP12QPaintDevice");
 int (*painter_end)(void *)=(void *)exported("_ZN8QPainter3endEv");
 void (*painter_destroy)(void *)=(void *)exported("_ZN8QPainterD1Ev");
 void (*fill_rectangle)(void *,const void *,const void *)=(void *)exported("_ZN8QPainter8fillRectERK5QRectRK6QColor");
 void (*color_construct)(void *,unsigned)=(void *)exported("_ZN6QColorC1Ej");
 void *store=calloc(1,256),*region=calloc(1,128),*painter=calloc(1,2048),*color=calloc(1,128),*device;int size[2]={800,480},rectangle[4]={0,0,799,479},point[2]={0,0};
 if(!store||!region||!painter||!color)fail("Qt backing-store caller storage");
 text("SS_ORIGINAL_QBACKINGSTORE_CONSTRUCTOR_ENTER\n");backing_construct(store,window);backing_resize(store,size);region_construct(region,0,0,800,480,0);
 text("SS_ORIGINAL_QBACKINGSTORE_BEGIN_PAINT_ENTER\n");begin(store,region);device=paint_device(store);if(!device)fail("Qt original backing paint device");
 text("SS_ORIGINAL_QPAINTER_CONSTRUCTOR_ENTER\n");painter_construct(painter,device);color_construct(color,0xff204080u);fill_rectangle(painter,rectangle,color);
 if(!painter_end(painter))fail("Qt actual painter end");painter_destroy(painter);end_paint(store);
 text("SS_ORIGINAL_QBACKINGSTORE_FLUSH_ENTER\n");flush(store,region,window,point);text("SS_ORIGINAL_QBACKINGSTORE_FLUSH_RETURN\n");
 {volatile u32 *scanout=(volatile u32 *)0x83000000;unsigned pixel;
 if(!(*(volatile u32 *)0x58001040&1)||*(volatile u32 *)0x58001080!=0x83000000||*(volatile u32 *)0x580010a0!=17||*(volatile u32 *)0x5800107c!=((479u<<16)|799u)||*(volatile u32 *)0x5800108c!=((479u<<16)|799u)||(*(volatile u32 *)0x58001018&64))fail("Original Qt scanout not active");
 for(pixel=0;pixel<800u*480u;pixel++)if(scanout[pixel]!=0xff204080u){printf("SS_ORIGINAL_QT_SCANOUT_PIXEL_MISMATCH:%u VALUE:%08X\n",pixel,scanout[pixel]);fail("Original Qt backing pixels mismatch");}
 text("SS_ORIGINAL_QT_QPAINTER_BACKING_STORE_800X480_ACTUAL_SCANOUT_PIXELS_PASS\n");}
#ifdef SS_COMPAT_QTGUI_UPDATES
 {unsigned frame;
 for(frame=0;frame<2;frame++){int dirty[4],x=frame?320:160,y=frame?192:96;unsigned pixel,value=frame?0xff4080a0u:0xff80a040u;volatile u32 *scanout=(volatile u32 *)0x83000000;
 region_destroy(region);region_construct(region,x,y,320,192,0);dirty[0]=x;dirty[1]=y;dirty[2]=x+319;dirty[3]=y+191;
 text("SS_ORIGINAL_QT_PARTIAL_REPAINT_ENTER\n");begin(store,region);device=paint_device(store);if(!device)fail("Qt partial repaint device");
 painter_construct(painter,device);color_construct(color,value);fill_rectangle(painter,dirty,color);if(!painter_end(painter))fail("Qt partial painter end");painter_destroy(painter);end_paint(store);flush(store,region,window,point);
 for(pixel=0;pixel<800u*480u;pixel++){unsigned px=pixel%800,py=pixel/800,expected=0xff204080u;
  if(px>=160&&px<480&&py>=96&&py<288)expected=0xff80a040u;
  if(frame&&px>=320&&px<640&&py>=192&&py<384)expected=0xff4080a0u;
  if(scanout[pixel]!=expected){printf("SS_ORIGINAL_QT_PARTIAL_FRAME:%u PIXEL:%u VALUE:%08X EXPECTED:%08X\n",frame+2,pixel,scanout[pixel],expected);fail("Original Qt partial repaint preservation");}
 }
 }
 text("SS_ORIGINAL_QT_THREE_DIRTY_REGION_UPDATES_ACTUAL_SCANOUT_PRESERVATION_PASS\n");}
#endif
 region_destroy(region);backing_destroy(store);free(color);free(painter);free(region);free(store);}
#endif
#ifdef SS_COMPAT_QTGUI_INPUT
 {void (*process)(unsigned)=(void *)exported("_ZN16QCoreApplication13processEventsE6QFlagsIN10QEventLoop17ProcessEventsFlagEE");
 unsigned (*buttons)(void)=(void *)exported("_ZN15QGuiApplication12mouseButtonsEv");uint64_t deadline;
 if(buttons())fail("Qt initial mouse state");text("SS_ORIGINAL_QT_USB_INPUT_READY\n");deadline=ss_compat_milliseconds()+5000;
 while(!(buttons()&1)&&ss_compat_milliseconds()<deadline){sched_yield();process(0);}if(!(buttons()&1))fail("Original Qt USB mouse press deadline");text("SS_ORIGINAL_QT_USB_MOUSE_PRESS_PASS\n");
 deadline=ss_compat_milliseconds()+5000;while((buttons()&1)&&ss_compat_milliseconds()<deadline){sched_yield();process(0);}if(buttons()&1)fail("Original Qt USB mouse release deadline");text("SS_ORIGINAL_QT_USB_MOUSE_RELEASE_PASS\n");}
#endif
 window_destroy(window);free(window);text("SS_ORIGINAL_QWINDOW_CONSTRUCT_SHOW_DESTROY_PASS\n");}
#endif
 app_destroy(app);free(app);
 text("SS_ORIGINAL_QGUIAPPLICATION_CONSTRUCT_DESTROY_PASS\n");}
#endif
}
