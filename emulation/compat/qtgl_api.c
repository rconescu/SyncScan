/* Owned ABI caller of reviewed original Qt5.6.3 OpenGL platform methods.
 * No vendor headers, proprietary runtime or factory UI. Original QWindow's
 * exported _ZThn8_N7QWindowD1Ev identifies the QSurface subobject offset8.
 */
#ifdef SS_COMPAT_QTQUICK_API
#include "qtquick_api.c"
#endif
#ifdef SS_COMPAT_QUICK_CLIP
/* Independent pixel-centre half-plane oracle. Rotation has cos=4/5,sin=3/5;
 * no pixel centre lies on an edge. This computes expectations only, never
 * draws or modifies guest/framebuffer pixels. */
static int ss_quick_clip_contains(unsigned pixel){
 static const int p[4][2]={{160,96},{480,336},{336,528},{16,288}};unsigned edge;
 int x=(int)(pixel%800)*2+1,y=(int)(pixel/800)*2+1;
 for(edge=0;edge<4;edge++){unsigned next=(edge+1)%4;int dx=p[next][0]-p[edge][0],dy=p[next][1]-p[edge][1];
  if((int64_t)dx*(y-2*p[edge][1])-(int64_t)dy*(x-2*p[edge][0])<0)return 0;}
 return 1;
}
#endif
static void ss_qtgl_apis(void){
 struct ss_static_plugin {void *(*instance)(void);const char *(*metadata)(void);};
 void (*register_plugin)(struct ss_static_plugin)=(void *)exported("_Z29qRegisterStaticPluginFunction13QStaticPlugin");
 struct ss_static_plugin plugin={(void *)exported("qt_plugin_instance"),(void *)exported("qt_plugin_query_metadata")};
 void (*app_construct)(void *,int *,char **,int)=(void *)exported("_ZN15QGuiApplicationC1ERiPPci");
 void (*app_destroy)(void *)=(void *)exported("_ZN15QGuiApplicationD1Ev");
 void (*window_construct)(void *,void *)=(void *)exported("_ZN7QWindowC1EPS_");
 void (*surface_type)(void *,int)=(void *)exported("_ZN7QWindow14setSurfaceTypeEN8QSurface11SurfaceTypeE");
 void (*window_resize)(void *,int,int)=(void *)exported("_ZN7QWindow6resizeEii");
 void (*window_show)(void *)=(void *)exported("_ZN7QWindow4showEv");
 void (*window_destroy)(void *)=(void *)exported("_ZN7QWindowD1Ev");
 void (*context_construct)(void *,void *)=(void *)exported("_ZN14QOpenGLContextC1EP7QObject");
 void (*context_destroy)(void *)=(void *)exported("_ZN14QOpenGLContextD1Ev");
 int (*create)(void *)=(void *)exported("_ZN14QOpenGLContext6createEv");
 int (*make_current)(void *,void *)=(void *)exported("_ZN14QOpenGLContext11makeCurrentEP8QSurface");
 void (*swap)(void *,void *)=(void *)exported("_ZN14QOpenGLContext11swapBuffersEP8QSurface");
 void (*done)(void *)=(void *)exported("_ZN14QOpenGLContext11doneCurrentEv");
 void (*format_construct)(void *)=(void *)exported("_ZN14QSurfaceFormatC1Ev");
 void (*format_destroy)(void *)=(void *)exported("_ZN14QSurfaceFormatD1Ev");
 void (*format_type)(void *,int)=(void *)exported("_ZN14QSurfaceFormat17setRenderableTypeENS_14RenderableTypeE");
 void (*format_version)(void *,int,int)=(void *)exported("_ZN14QSurfaceFormat10setVersionEii");
 void (*set_format)(void *,const void *)=(void *)exported("_ZN14QOpenGLContext9setFormatERK14QSurfaceFormat");
 void *app=calloc(1,2048),*window=calloc(1,2048),*context=calloc(1,2048),*format=calloc(1,128),*surface;
 char name[]="SyncScan-original-Qt-GL-lab",flag[]="-platform",platform[]="qnx";char *argv[]={name,flag,platform,0};int argc=3;unsigned i;
 if(!app||!window||!context||!format)fail("Qt GL opaque storage");
 register_plugin(plugin);text("SS_ORIGINAL_QT_GL_APPLICATION_ENTER\n");app_construct(app,&argc,argv,0x050603);
 window_construct(window,0);surface_type(window,1);window_resize(window,800,480);
 text("SS_ORIGINAL_QT_GL_WINDOW_SHOW_ENTER\n");window_show(window);surface=(char *)window+8;
 /* A normal Qt window must dispatch its real queued expose before swapping. */
 {void (*process)(unsigned)=(void *)exported("_ZN16QCoreApplication13processEventsE6QFlagsIN10QEventLoop17ProcessEventsFlagEE");process(0);}
 context_construct(context,0);format_construct(format);format_type(format,2);format_version(format,2,0);set_format(context,format);format_destroy(format);free(format);
 text("SS_ORIGINAL_QT_GL_CONTEXT_CREATE_ENTER\n");if(!create(context))fail("Original Qt GL context create");text("SS_ORIGINAL_QT_GL_CONTEXT_CREATE_RETURN\n");
 if(!make_current(context,surface))fail("Original Qt GL make current");text("SS_ORIGINAL_QT_GL_MAKE_CURRENT_RETURN\n");
 glClearColor(0.1254902f,0.2509804f,0.5019608f,1.0f);glClear(GL_COLOR_BUFFER_BIT);if(glGetError())fail("Qt GL actual Mesa clear");
#ifdef SS_COMPAT_QTQUICK_API
 ss_qtquick_apis(context);
#endif
#ifdef SS_QTGL_CLIENT_EDGE
#include "gles_client_edges.c"
#endif
#ifdef SS_COMPAT_QTGL_PAINTER
 {void (*device_construct)(void *,int,int)=(void *)exported("_ZN18QOpenGLPaintDeviceC1Eii");
 void (*device_destroy)(void *)=(void *)exported("_ZN18QOpenGLPaintDeviceD1Ev");
 void (*painter_construct)(void *,void *)=(void *)exported("_ZN8QPainterC1EP12QPaintDevice");
 int (*painter_end)(void *)=(void *)exported("_ZN8QPainter3endEv");
 int (*painter_active)(const void *)=(void *)exported("_ZNK8QPainter8isActiveEv");
 void (*painter_destroy)(void *)=(void *)exported("_ZN8QPainterD1Ev");
 void (*fill)(void *,const void *,const void *)=(void *)exported("_ZN8QPainter8fillRectERK5QRectRK6QColor");
 void (*color_construct)(void *,unsigned)=(void *)exported("_ZN6QColorC1Ej");
 void *device=calloc(1,512),*painter=calloc(1,2048),*color=calloc(1,128);int rectangle[4]={160,96,479,287};
 if(!device||!painter||!color)fail("Original Qt GL painter storage");
 text("SS_ORIGINAL_QT_OPENGL_PAINT_DEVICE_ENTER\n");device_construct(device,800,480);
 text("SS_ORIGINAL_QT_OPENGL_PAINTER_ENTER\n");painter_construct(painter,device);color_construct(color,0xff80a040u);
 text("SS_ORIGINAL_QT_OPENGL_FILL_RECT_ENTER\n");fill(painter,rectangle,color);if(!painter_active(painter))fail("Original Qt GL painter never active");
 /* Matching Qt5.6.3 QOpenGL2PaintEngineEx::end explicitly returns false.
  * Require its observed result, actual inactive state and real GL error check,
  * then verify every presented pixel; never infer failure/success from one flag. */
 if(painter_end(painter)!=0||painter_active(painter)||glGetError()!=GL_NO_ERROR)fail("Original Qt GL actual cleanup/state/error");
 painter_destroy(painter);device_destroy(device);free(color);free(painter);free(device);
 text("SS_ORIGINAL_QT_OPENGL_PAINTER_FILL_RECT_RETURN\n");}
#endif
 text("SS_ORIGINAL_QT_GL_SWAP_ENTER\n");swap(context,surface);text("SS_ORIGINAL_QT_GL_SWAP_RETURN\n");
 if(!(*(volatile u32 *)0x58001040&1)||*(volatile u32 *)0x58001080!=0x83000000||*(volatile u32 *)0x580010a0!=17||*(volatile u32 *)0x5800107c!=((479u<<16)|799u)||*(volatile u32 *)0x5800108c!=((479u<<16)|799u)||(*(volatile u32 *)0x58001018&64))fail("Qt GL actual scanout disabled");
#ifdef SS_COMPAT_QUICK_CLIP
 {unsigned mismatches=0,actual_count=0,expected_count=0,first[480],last[480];
 for(i=0;i<480;i++){first[i]=800;last[i]=0;}
#endif
 for(i=0;i<800u*480u;i++){unsigned expected=0xff204080u;
#ifdef SS_COMPAT_QUICK_CLIP
 if(ss_quick_clip_contains(i))expected=0xff80a040u;
#elif defined(SS_COMPAT_QTGL_PAINTER) || defined(SS_COMPAT_QUICK_SCENE)
 if(i%800>=160&&i%800<480&&i/800>=96&&i/800<288)expected=0xff80a040u;
#endif
#ifdef SS_COMPAT_QUICK_CLIP
 if(expected==0xff80a040u)expected_count++;
 if(((volatile u32 *)0x83000000)[i]==0xff80a040u){actual_count++;if(first[i/800]>i%800)first[i/800]=i%800;last[i/800]=i%800;}
 if(((volatile u32 *)0x83000000)[i]!=expected){if(mismatches<8)printf("SS_QT_GL_PIXEL_MISMATCH:%u VALUE:%08X EXPECTED:%08X\n",i,((volatile u32 *)0x83000000)[i],expected);mismatches++;}
#else
 if(((volatile u32 *)0x83000000)[i]!=expected){printf("SS_QT_GL_PIXEL_MISMATCH:%u VALUE:%08X EXPECTED:%08X\n",i,((volatile u32 *)0x83000000)[i],expected);fail("Original Qt GL actual scanout pixels");}
#endif
 }
#ifdef SS_COMPAT_QUICK_CLIP
 if(mismatches){printf("SS_QUICK_CLIP_DIFFERENCES:%u ACTUAL:%u EXPECTED:%u\n",mismatches,actual_count,expected_count);
 for(i=0;i<480;i++)if(i%24==0||(i>=94&&i<=104))printf("SS_QUICK_CLIP_ACTUAL_ROW:%u FIRST:%u LAST:%u\n",i,first[i],last[i]);fail("Original Qt GL actual scanout pixels");}}
#endif
 text("SS_ORIGINAL_QT_GL_CONTEXT_WINDOW_SWAP_800X480_PIXELS_PASS\n");
#ifdef SS_COMPAT_QUICK_CLIP
 text("SS_ORIGINAL_QUICK_ROTATED_CLIP_384000_PIXELS_PASS\n");
#endif
 done(context);window_destroy(window);context_destroy(context);app_destroy(app);free(context);free(window);free(app);
 text("SS_ORIGINAL_QT_GL_FULL_LIFECYCLE_PASS\n");
}
