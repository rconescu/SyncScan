#ifdef SS_COMPAT_QUICK_QML
#include "qtquick_qml.c"
#endif
/* Owned caller of exact reviewed original Quick public RenderControl/window
 * methods. First stage validates real construction/destruction inside the
 * already qualified original GL context. No Ford screen or QNX claim.
 */
static void ss_qtquick_apis(void *context){
 void (*control_construct)(void *,void *)=(void *)exported("_ZN19QQuickRenderControlC1EP7QObject");
 void (*control_destroy)(void *)=(void *)exported("_ZN19QQuickRenderControlD1Ev");
 void (*window_construct)(void *,void *)=(void *)exported("_ZN12QQuickWindowC1EP19QQuickRenderControl");
 void (*window_destroy)(void *)=(void *)exported("_ZN12QQuickWindowD1Ev");
 void (*resize)(void *,int,int)=(void *)exported("_ZN7QWindow6resizeEii");
 void *control=calloc(1,2048),*window=calloc(1,4096);unsigned i;(void)context;
 if(!control||!window)fail("Original Quick opaque storage");memset((char *)control+1024,0x71,1024);memset((char *)window+2048,0x72,2048);
 text("SS_ORIGINAL_QUICK_RENDER_CONTROL_CONSTRUCTOR_ENTER\n");control_construct(control,0);text("SS_ORIGINAL_QUICK_RENDER_CONTROL_CONSTRUCTOR_RETURN\n");
 text("SS_ORIGINAL_QUICK_WINDOW_CONSTRUCTOR_ENTER\n");window_construct(window,control);text("SS_ORIGINAL_QUICK_WINDOW_CONSTRUCTOR_RETURN\n");resize(window,800,480);
#ifdef SS_COMPAT_QUICK_SCENE
 ss_native_console_probe();
 {unsigned char pixel[4];glColorMask(GL_FALSE,GL_TRUE,GL_FALSE,GL_TRUE);
 glClearColor(1,128.0f/255,1,1);glClear(GL_COLOR_BUFFER_BIT);glFinish();
 glReadPixels(0,0,1,1,GL_RGBA,GL_UNSIGNED_BYTE,pixel);
 if(pixel[0]!=32||pixel[1]!=128||pixel[2]!=128||pixel[3]!=255||glGetError())fail("Actual Mesa color write mask");
 glColorMask(GL_TRUE,GL_TRUE,GL_TRUE,GL_TRUE);glClearColor(32.0f/255,64.0f/255,128.0f/255,1);glClear(GL_COLOR_BUFFER_BIT);
 text("SS_ACTUAL_MESA_COLOR_CHANNEL_MASK_PRESERVATION_PASS\n");}
 {void (*initialize)(void *,void *)=(void *)exported("_ZN19QQuickRenderControl10initializeEP14QOpenGLContext");
 void (*polish)(void *)=(void *)exported("_ZN19QQuickRenderControl11polishItemsEv");
 int (*sync)(void *)=(void *)exported("_ZN19QQuickRenderControl4syncEv");
 void (*render)(void *)=(void *)exported("_ZN19QQuickRenderControl6renderEv");
 void (*invalidate)(void *)=(void *)exported("_ZN19QQuickRenderControl10invalidateEv");
 void *(*content)(const void *)=(void *)exported("_ZNK12QQuickWindow11contentItemEv");
 void (*rectangle_construct)(void *,void *)=(void *)exported("_ZN15QQuickRectangleC1EP10QQuickItem");
 void (*item_destroy)(void *)=(void *)exported("_ZN10QQuickItemD1Ev");
 void (*set_x)(void *,double)=(void *)exported("_ZN10QQuickItem4setXEd");
 void (*set_y)(void *,double)=(void *)exported("_ZN10QQuickItem4setYEd");
 void (*set_width)(void *,double)=(void *)exported("_ZN10QQuickItem8setWidthEd");
 void (*set_height)(void *,double)=(void *)exported("_ZN10QQuickItem9setHeightEd");
 void (*window_color)(void *,const void *)=(void *)exported("_ZN12QQuickWindow8setColorERK6QColor");
 void (*rectangle_color)(void *,const void *)=(void *)exported("_ZN15QQuickRectangle8setColorERK6QColor");
 void (*color_construct)(void *,unsigned)=(void *)exported("_ZN6QColorC1Ej");
 void *rectangle=0,*color=calloc(1,128),*root=content(window);
#ifdef SS_COMPAT_QUICK_QML
 rectangle=ss_quick_qml_create(root);
#else
 rectangle=calloc(1,4096);
#endif
 if(!rectangle||!color||!root)fail("Original Quick scene storage/root");
#ifndef SS_COMPAT_QUICK_QML
 memset((char *)rectangle+2048,0x73,2048);
 /* Exact retained private rectangle ABI is version-pinned, not a public or
  * cross-release integration promise. Its complete derived state is private
  * data; the original base destructor releases it after scene invalidation. */
 rectangle_construct(rectangle,root);set_x(rectangle,160.0);set_y(rectangle,96.0);set_width(rectangle,320.0);set_height(rectangle,192.0);
 color_construct(color,0xff80a040u);rectangle_color(rectangle,color);
#endif
 color_construct(color,0xff204080u);window_color(window,color);
 text("SS_ORIGINAL_QUICK_INITIALIZE_ENTER\n");initialize(control,context);text("SS_ORIGINAL_QUICK_INITIALIZE_RETURN\n");
 polish(control);if(!sync(control))fail("Original Quick scene synchronization");text("SS_ORIGINAL_QUICK_RENDER_ENTER\n");render(control);
 if(glGetError()!=GL_NO_ERROR)fail("Original Quick renderer GL error");text("SS_ORIGINAL_QUICK_RENDER_RETURN\n");
 invalidate(control);
#ifdef SS_COMPAT_QUICK_QML
 ss_quick_qml_destroy(rectangle);
#else
 for(i=2048;i<4096;i++)if(((unsigned char *)rectangle)[i]!=0x73)fail("Original Quick rectangle storage bound");
 item_destroy(rectangle);free(rectangle);
#endif
 free(color);
 text("SS_ORIGINAL_QUICK_SCENE_RENDER_INVALIDATE_DESTROY_PASS\n");}
#endif
 for(i=1024;i<2048;i++)if(((unsigned char *)control)[i]!=0x71)fail("Original Quick control storage bound");
 for(i=2048;i<4096;i++)if(((unsigned char *)window)[i]!=0x72)fail("Original Quick window storage bound");
 window_destroy(window);control_destroy(control);free(window);free(control);
 text("SS_ORIGINAL_QUICK_CONTROL_WINDOW_CONSTRUCT_DESTROY_PASS\n");
}
