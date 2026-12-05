/* SyncScan's own offline touchscreen renderer. SDL is a platform adapter, not
 * a factory SYNC replica. No network, audio, CAN device or physical writer. */
#if defined(__APPLE__)
#define _DARWIN_C_SOURCE 1
#endif
#define _POSIX_C_SOURCE 200809L
#include <SDL.h>
#include "syncscan/runtime.h"
#include "syncscan/offline.h"
#include "journal.h"
#include "font8x8_basic.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include <fcntl.h>
#include <errno.h>

enum { WIDTH=800, HEIGHT=480, WINDOW_HEIGHT=552, MAX_BUTTONS=32 };
enum { BACKUP=10, PREVIEW, APPLY, CANCEL, UNDO, RECONCILE, STORAGE, HISTORY,
 NIGHT, SAVE, LAYOUT, WARNING, SCENARIO=100 };
typedef struct {SDL_Rect rect;int action,enabled;} button;
typedef struct {
 SDL_Window *window;SDL_Renderer *renderer;SDL_Texture *font;ss_app *app;ss_runtime runtime;
 ss_native_journal journal;ss_app_view view;button buttons[MAX_BUTTONS];int count;
 int running,simulated,page,dialog,pending[SS_MAX_CONFIG],owned,dirty;
 uint64_t token;unsigned selected,events;char notice[161];
 double graph[4][60];unsigned graph_at,graph_count;uint32_t foreground,muted,card,background;
} ui;
static void color(ui *u,uint32_t c){SDL_SetRenderDrawColor(u->renderer,(c>>16)&255,(c>>8)&255,c&255,255);}
static void box(ui *u,int x,int y,int w,int h,uint32_t c){SDL_Rect r={x,y,w,h};color(u,c);SDL_RenderFillRect(u->renderer,&r);}
#ifdef SS_NATIVE_GLES2
static int font_texture(ui *u){
 uint8_t pixels[128*64*4];unsigned ch,row,col;memset(pixels,0,sizeof(pixels));
 for(ch=0;ch<128;ch++)for(row=0;row<8;row++)for(col=0;col<8;col++){
  unsigned offset=(((ch/16)*8+row)*128+(ch%16)*8+col)*4;
  pixels[offset]=pixels[offset+1]=pixels[offset+2]=255;pixels[offset+3]=(font8x8_basic[ch][row]&(1u<<col))?255:0;
 }
 u->font=SDL_CreateTexture(u->renderer,SDL_PIXELFORMAT_RGBA32,SDL_TEXTUREACCESS_STATIC,128,64);
 return u->font&&SDL_UpdateTexture(u->font,NULL,pixels,128*4)==0&&SDL_SetTextureBlendMode(u->font,SDL_BLENDMODE_BLEND)==0;
}
#endif
static void text(ui *u,int x,int y,const char *s,int scale,uint32_t c){
 size_t n=0;int row,col;color(u,c);
 if(u->font){
  SDL_SetTextureColorMod(u->font,(uint8_t)(c>>16),(uint8_t)(c>>8),(uint8_t)c);
  while(*s&&n++<100){unsigned ch=(unsigned char)*s++;SDL_Rect source,destination;if(ch>=128)ch='?';source=(SDL_Rect){(int)(ch%16)*8,(int)(ch/16)*8,8,8};destination=(SDL_Rect){x,y,8*scale,8*scale};if(SDL_RenderCopy(u->renderer,u->font,&source,&destination))return;x+=8*scale;}return;
 }
 while(*s&&n++<100){unsigned ch=(unsigned char)*s++;if(ch>=128)ch='?';
  for(row=0;row<8;row++)for(col=0;col<8;col++)if(font8x8_basic[ch][row]&(1u<<col)){SDL_Rect r={x+col*scale,y+row*scale,scale,scale};SDL_RenderFillRect(u->renderer,&r);}
  x+=8*scale;
 }
}
static void label(ui *u,int x,int y,const char *s){text(u,x,y,s,2,u->foreground);}
static void note(ui *u,const char *s){snprintf(u->notice,sizeof(u->notice),"%s",s);u->dirty=1;}
static void control(ui *u,int x,int y,int w,const char *title,int action,int enabled){
 if(u->count>=MAX_BUTTONS)return;
 u->buttons[u->count++]=(button){{x,y,w,44},action,enabled};
 box(u,x,y,w,44,enabled?0x245a81:u->card);text(u,x+10,y+14,title,strlen(title)*16u+20u>(unsigned)w?1:2,enabled?0xffffff:u->muted);
}
static const char *config_name(size_t i){static const char *names[]={"Welcome lights","Lock feedback","Courtesy seconds"};return i<3?names[i]:"Setting";}
static int render(void *context,const ss_app *app){
 ui *u=context;char line[160];size_t i;int unlocked; (void)app;
 if(ss_app_read_view(u->app,&u->view)!=SS_COMPLETE)return SS_ERROR;
 u->foreground=u->runtime.night?0xe4eaf0:0x152632;u->muted=u->runtime.night?0x9cabb8:0x4c6274;
 u->card=u->runtime.night?0x23313d:0xdce7ef;u->background=u->runtime.night?0x111c25:0xf4f7fa;
 box(u,0,0,WIDTH,WINDOW_HEIGHT,u->background);u->count=0;unlocked=u->view.fresh_park&&!u->view.blocked;
 text(u,20,15,"SyncScan",3,u->foreground);text(u,220,22,u->simulated?"APPLICATION SIMULATION":"NO QUALIFIED RADIO CONNECTION",2,0x977200);
 snprintf(line,sizeof(line),"%s | %s",u->view.profile_name,u->view.fresh_park?"Parked":u->view.surface==1?"Driving dashboard":"Controls locked");label(u,20,54,line);
 if(u->dialog){
  label(u,24,113,"Review setting change");
  snprintf(line,sizeof(line),"%s: %d -> %d",config_name(u->selected),u->view.config_values[u->selected],u->pending[u->selected]);label(u,24,158,line);
  label(u,24,202,"Only the selected setting will change.");
  text(u,24,236,"A verified backup and durable change record are required.",1,u->muted);
  control(u,24,290,330,"Apply simulated change",APPLY,unlocked&&u->journal.healthy);
  control(u,380,290,170,"Cancel",CANCEL,1);
 }else if(u->page==1){
  label(u,24,102,"Storage Manager");
  if(u->view.storage.total){snprintf(line,sizeof(line),"Total %.1f MiB | Free %.1f MiB",u->view.storage.total/1048576.0,u->view.storage.available/1048576.0);label(u,24,149,line);
   snprintf(line,sizeof(line),"Test reserve %.1f MiB | Recovery %.1f MiB",u->view.storage.minimum_free/1048576.0,u->view.storage.recovery_reserve/1048576.0);label(u,24,187,line);
  }else label(u,24,149,"Storage information is unavailable.");
  text(u,24,220,"Capacity is saved or simulated; reserves are test settings.",1,u->muted);
  text(u,24,245,"No factory package deletion or internal cleanup is enabled.",1,u->muted);
  control(u,24,283,230,"Back",-1,1);
 }else if(u->page==2){
  label(u,24,102,"Change History and Recovery");
  snprintf(line,sizeof(line),"Durable records: %u / %u",u->journal.records,SS_NATIVE_RECORD_LIMIT);label(u,24,145,line);
  label(u,24,185,u->journal.pending?"Recovery required: verify current settings.":u->journal.has_last?"Last change has verified read-back.":"No verified change to undo.");
  control(u,24,235,320,"Undo last setting change",UNDO,unlocked&&u->journal.has_last&&u->journal.last_kind==0);
  control(u,365,235,310,"Reconcile interrupted change",RECONCILE,u->journal.pending&&u->view.fresh_park);
  control(u,24,293,230,"Back",-1,1);
 }else switch(u->view.menu){
 case SS_HOME:
  label(u,24,104,u->simulated?"Shared production engine is running.":"Vehicle connection has not been qualified.");
  text(u,24,143,"This is SyncScan's own interface. No factory SYNC software is running.",1,u->muted);
  control(u,24,181,230,"Storage Manager",STORAGE,1);control(u,277,181,245,"Change History",HISTORY,1);
  control(u,24,245,230,u->runtime.night?"Day mode":"Night mode",NIGHT,u->view.fresh_park);
  control(u,277,245,245,"Save preferences",SAVE,unlocked&&u->journal.healthy);
  break;
 case SS_CONFIGURATION:
  label(u,24,103,"Settings");
  if(!u->view.config_mask){label(u,24,155,"Current vehicle settings are unavailable.");break;}
  for(i=0;i<u->view.config_count&&i<3;i++)if(u->view.config_mask&(1u<<i)){
   snprintf(line,sizeof(line),"%s: %d",config_name(i),u->view.config_values[i]);label(u,24,148+(int)i*54,line);
   control(u,430,134+(int)i*54,190,"Review change",PREVIEW+(int)i+1000,unlocked&&u->journal.healthy);
  }
  control(u,24,310,230,"Back up settings",BACKUP,unlocked&&u->journal.healthy);control(u,280,310,245,"Change History",HISTORY,1);break;
 case SS_SERVICES:
  label(u,24,106,"No physical service is qualified.");
  text(u,24,153,"Services require documented procedures, verified Park and recovery.",1,u->muted);
  text(u,24,180,"No module reset, calibration or security procedure is available.",1,u->muted);break;
 case SS_DIAGNOSTICS:
  if(!u->view.simulated||u->view.apim_only){label(u,24,106,"Vehicle diagnostic connection is unavailable.");break;}
  snprintf(line,sizeof(line),"Virtual modules: %zu | Stored faults: %zu",u->view.module_count,u->view.dtc_count);label(u,24,106,line);
  text(u,24,145,"Read-only observations from the shared virtual vehicle provider.",1,u->muted);
  if(u->view.dtc_count)label(u,24,183,"P0128 - Coolant temperature below range");
  label(u,24,225,"No physical scan or fault clearing is enabled.");break;
 case SS_GAUGES:
  if(!u->view.pid_mask){label(u,24,106,"Telemetry is unavailable for this profile.");break;}
  for(i=0;i<u->view.pid_count&&i<4;i++){if(u->view.pid_mask&(1u<<i)){
   int x=24+(int)(i%2)*386,y=99+(int)(i/2)*125;unsigned k;
   box(u,x,y,365,113,u->card);text(u,x+12,y+12,ss_definitions.pids[i].title,2,u->muted);
   if(u->view.valid_pids&(1u<<i))snprintf(line,sizeof(line),"%.1f %s",u->view.pid_values[i],ss_definitions.pids[i].unit);else snprintf(line,sizeof(line),"Unavailable");text(u,x+12,y+40,line,3,u->foreground);
   color(u,0x2787ad);for(k=1;k<u->graph_count;k++){
    unsigned a=(u->graph_at+60-u->graph_count+k-1)%60,b=(a+1)%60;double scale=i==0?7000:i==1?180:i==2?150:18;
    if(u->graph[i][a]>=0&&u->graph[i][b]>=0)SDL_RenderDrawLine(u->renderer,x+12+(int)(k-1)*5,y+108-(int)(u->graph[i][a]/scale*28),x+12+(int)k*5,y+108-(int)(u->graph[i][b]/scale*28));
   }
  }}break;
 case SS_RADIO_ENHANCEMENTS:
  label(u,24,106,"Audio and display settings");label(u,24,151,"Radio controls have not been qualified.");
  text(u,24,195,"Factory EQ presets and adjustable equalizers are separate capabilities.",1,u->muted);
  control(u,24,240,230,"Change History",HISTORY,1);break;
 default:return SS_ERROR;
 }
 if(!u->dialog){const char *names[]={"Home","Config","Services","Diagnostics","Gauges","Radio"};for(i=0;i<6;i++)control(u,(int)i*133,416,132,names[i],200+(int)i,u->view.surface==0||i==SS_GAUGES);}
 box(u,0,366,800,43,u->card);text(u,18,378,u->notice[0]?u->notice:u->view.blocked?"A previous operation needs recovery.":"Offline. No physical vehicle operations are enabled.",1,u->foreground);
 box(u,0,480,800,72,0x142536);text(u,12,488,"SIMULATOR INPUTS - not radio controls",1,0xffffff);
 if(u->simulated){control(u,12,503,120,"Park",SCENARIO+SS_PARKED,1);control(u,142,503,120,"Drive",SCENARIO+SS_DRIVING,1);control(u,272,503,120,"Reverse",SCENARIO+SS_REVERSE,1);control(u,402,503,170,"Unknown gear",SCENARIO+SS_UNKNOWN_GEAR,1);control(u,582,503,205,"Disconnect",SCENARIO+SS_DISCONNECT,1);}
 SDL_RenderPresent(u->renderer);
#ifdef SYNCSCAN_COMPAT_RUNTIME
 /* Internal actual-executable receipt. Not a new UI or a physical adapter. */
 {static int reported;if(!reported){char receipt[256];int n=snprintf(receipt,sizeof(receipt),"SS_NATIVE_GRAPHICS_ENGINE simulated=%u modules=%u fresh_park=%u apim_only=%u\n",(unsigned)u->view.simulated,(unsigned)u->view.module_count,(unsigned)u->view.fresh_park,(unsigned)u->view.apim_only);if(n>0&&(size_t)n<sizeof(receipt))(void)write(1,receipt,(size_t)n);reported=1;}}
#endif
 u->dirty=0;return SS_COMPLETE;
}
static int release_display(void *context){ui *u=context;
 box(u,0,0,WIDTH,WINDOW_HEIGHT,0x111c25);text(u,30,150,"Factory interface has priority",2,0xffffff);text(u,30,205,"SyncScan yields. This is not a camera simulation.",1,0xaec5d5);
 /* Host simulation retains its external controls so Park can be supplied.
  * A real radio adapter must release its surface, and remains unqualified. */
 u->count=0;control(u,12,503,120,"Park",SCENARIO+SS_PARKED,u->simulated);SDL_RenderPresent(u->renderer);return SS_COMPLETE;
}
static int save_preferences(void *context,const uint8_t *p,size_t n){ui *u=context;int fd,ok;struct stat s;
 if(!u->journal.healthy||u->journal.directory<0||n!=SS_RUNTIME_STATE)return SS_ERROR;
 fd=openat(u->journal.directory,".preferences.tmp",O_CREAT|O_EXCL|O_NOFOLLOW|O_WRONLY,0600);if(fd<0)return SS_ERROR;
 ok=write(fd,p,n)==(ssize_t)n&&fsync(fd)==0;close(fd);if(!ok){unlinkat(u->journal.directory,".preferences.tmp",0);return SS_ERROR;}
 if(fstatat(u->journal.directory,"preferences.bin",&s,AT_SYMLINK_NOFOLLOW)==0&&(!S_ISREG(s.st_mode)||s.st_nlink!=1||s.st_uid!=getuid()))return SS_ERROR;
 if(renameat(u->journal.directory,".preferences.tmp",u->journal.directory,"preferences.bin")<0||fsync(u->journal.directory)<0)return SS_ERROR;
 return SS_COMPLETE;
}
static void act(ui *u,int action){int result=0;size_t i;
 u->events++;u->dirty=1;(void)ss_app_read_view(u->app,&u->view);
 if(action>=SCENARIO&&action<SCENARIO+SS_SCENARIO_COUNT){u->dialog=0;u->page=0;u->token=0;result=ss_app_scenario(u->app,action-SCENARIO)==SS_COMPLETE;}
 else if(action>=200&&action<206){u->page=0;result=ss_runtime_menu(&u->runtime,(unsigned)(action-200))==SS_COMPLETE;}
 else if(action>=1000+PREVIEW&&action<1000+PREVIEW+SS_MAX_CONFIG){
  u->selected=(unsigned)(action-1000-PREVIEW);i=u->selected;
  if(i<u->view.config_count&&u->view.fresh_park&&u->journal.healthy&&ss_native_backup(&u->journal,u->app)){
   memcpy(u->pending,u->view.config_values,sizeof(u->pending));u->pending[i]=u->pending[i]>=ss_definitions.config[i].maximum?ss_definitions.config[i].minimum:u->pending[i]+1;
   u->token=ss_app_prepare(u->app,1u<<i,u->pending,u->view.config_count,1);u->dialog=u->token!=0;result=u->dialog;
  }
 }else switch(action){
 case -1:u->page=0;result=1;break;
 case STORAGE:u->page=1;result=1;break;
 case HISTORY:u->page=2;result=1;break;
 case BACKUP:result=ss_native_backup(&u->journal,u->app);break;
 case APPLY:result=ss_app_commit(u->app,u->token,1)==SS_COMPLETE;u->token=0;u->dialog=0;
  (void)ss_app_read_view(u->app,&u->view);result=result&&u->view.transaction==SS_TX_VERIFIED&&!u->view.blocked&&!u->journal.pending;break;
 case CANCEL:u->dialog=0;u->token=0;result=1;break;
 case UNDO:result=ss_native_undo(&u->journal,u->app);break;
 case RECONCILE:result=ss_native_reconcile(&u->journal,u->app);break;
 case NIGHT:result=ss_runtime_preferences(&u->runtime,u->runtime.dashboard,!u->runtime.night)==SS_COMPLETE;break;
 case SAVE:result=ss_runtime_save(&u->runtime)==SS_COMPLETE;break;
 default:break;
 }
 note(u,result?(u->simulated?"Completed. Simulation changes do not affect a vehicle.":"Completed."):u->journal.pending?"Change outcome needs review. Open Change History.":"Unavailable. Check Park, connection and recovery status.");
#ifdef SYNCSCAN_COMPAT_RUNTIME
 {char receipt[128];ss_app_view actual;if(ss_app_read_view(u->app,&actual)==SS_COMPLETE){int n=snprintf(receipt,sizeof(receipt),"SS_NATIVE_GRAPHICS_ACTION action=%d result=%d menu=%u simulated=%u\n",action,result,(unsigned)actual.menu,(unsigned)actual.simulated);if(n>0&&(size_t)n<sizeof(receipt))write(1,receipt,(size_t)n);}}
#endif
}
static void pointer(ui *u,int x,int y){int i;for(i=u->count-1;i>=0;i--){SDL_Rect r=u->buttons[i].rect;if(x>=r.x&&x<r.x+r.w&&y>=r.y&&y<r.y+r.h){if(u->buttons[i].enabled)act(u,u->buttons[i].action);else note(u,"This action is unavailable in the current state.");return;}}}
static void event(ui *u,SDL_Event *e){
 if(e->type==SDL_QUIT)u->running=0;
 else if(e->type==SDL_MOUSEBUTTONUP&&e->button.button==SDL_BUTTON_LEFT)pointer(u,e->button.x,e->button.y);
 else if(e->type==SDL_FINGERUP)pointer(u,(int)(e->tfinger.x*WIDTH),(int)(e->tfinger.y*(u->simulated?WINDOW_HEIGHT:HEIGHT)));
 else if(e->type==SDL_KEYUP&&e->key.keysym.sym==SDLK_ESCAPE){u->dialog=0;u->page=0;u->token=0;u->dirty=1;}
 else if(e->type==SDL_WINDOWEVENT&&e->window.event==SDL_WINDOWEVENT_EXPOSED)u->dirty=1;
}
static int self_test(ui *u,const char *folder){SDL_Event e;ss_app_view v;char path[4096],pixel_hash[65];uint8_t digest[32];FILE *f;SDL_Surface *s;unsigned frames=0,i;int checks=0;
#define CHECK(x) do{if(!(x)){fprintf(stderr,"Native acceptance check failed: %s\n",#x);return 0;}checks++;}while(0)
#define FRAME() do{CHECK(ss_runtime_render(&u->runtime)==SS_COMPLETE);frames++;}while(0)
#define TOUCH(px,py) do{memset(&e,0,sizeof(e));e.type=SDL_FINGERUP;e.tfinger.x=(float)(px)/WIDTH;e.tfinger.y=(float)(py)/WINDOW_HEIGHT;CHECK(SDL_PushEvent(&e)==1);while(SDL_PollEvent(&e))event(u,&e);}while(0)
 CHECK(u->simulated&&u->journal.healthy&&!u->view.apim_only);FRAME();TOUCH(190,435);FRAME();CHECK(u->view.menu==SS_CONFIGURATION);
 TOUCH(470,155);FRAME();CHECK(u->dialog);TOUCH(430,310);FRAME();CHECK(!u->dialog&&u->journal.records==0);
 TOUCH(470,155);FRAME();CHECK(u->dialog);TOUCH(130,310);FRAME();CHECK(u->journal.records==2&&u->view.transaction==SS_TX_VERIFIED);
 CHECK(ss_native_undo(&u->journal,u->app));CHECK(!ss_native_undo(&u->journal,u->app));FRAME();CHECK(u->journal.records==4);
 TOUCH(190,525);FRAME();CHECK(u->view.surface==1);CHECK(ss_app_navigate(u->app,SS_CONFIGURATION)!=SS_COMPLETE);
 TOUCH(320,525);FRAME();CHECK(ss_app_surface(u->app)==2);TOUCH(70,525);FRAME();CHECK(ss_app_surface(u->app)==0);
 CHECK(ss_app_scenario(u->app,SS_UNKNOWN_GEAR)==SS_COMPLETE);FRAME();CHECK(!u->view.fresh_park);CHECK(ss_app_backup(u->app)!=SS_COMPLETE);
 CHECK(ss_app_scenario(u->app,SS_PARKED)==SS_COMPLETE);CHECK(ss_app_step(u->app,4)==SS_COMPLETE);CHECK(ss_runtime_menu(&u->runtime,SS_GAUGES)==SS_COMPLETE);FRAME();CHECK(ss_app_read_view(u->app,&v)==SS_COMPLETE&&v.valid_pids);
 {int w,h;CHECK(SDL_GetRendererOutputSize(u->renderer,&w,&h)==0&&w>0&&h>0&&w<=3200&&h<=2400);s=SDL_CreateRGBSurfaceWithFormat(0,w,h,32,SDL_PIXELFORMAT_ARGB8888);}CHECK(s!=NULL);CHECK(SDL_RenderReadPixels(u->renderer,NULL,s->format->format,s->pixels,s->pitch)==0);
 CHECK(ss_sha256_hash(s->pixels,(size_t)s->pitch*(size_t)s->h,digest));for(i=0;i<32;i++)snprintf(pixel_hash+2*i,3,"%02x",digest[i]);
 CHECK(snprintf(path,sizeof(path),"%s/native-frame.bmp",folder)>0);CHECK(SDL_SaveBMP(s,path)==0);SDL_FreeSurface(s);
 snprintf(path,sizeof(path),"%s/native-acceptance.json",folder);f=fopen(path,"wx");CHECK(f!=NULL);
 fprintf(f,"{\"kind\":\"native-SyncScan-touchscreen-acceptance\",\"passed\":true,\"checks\":%d,\"rendered_frames\":%u,\"input_events\":%u,\"durable_records\":%u,\"offline\":true,\"driver\":\"%s\",\"rendered_pixel_sha256\":\"%s\",\"QNX\":false,\"factory_SYNC\":false,\"physical_vehicle\":false}\n",checks,frames,u->events,u->journal.records,SDL_GetCurrentVideoDriver(),pixel_hash);CHECK(fclose(f)==0);return 1;
#undef CHECK
#undef FRAME
#undef TOUCH
}
int main(int argc,char **argv){
 ui u;ss_platform platform;ss_runtime_hooks hooks;const char *profile=NULL,*state=NULL,*test=NULL;uint64_t total=0,available=0;int i,result=1;uint32_t next;
 memset(&u,0,sizeof(u));u.journal.directory=u.journal.lock=-1;u.running=1;u.dirty=1;
 for(i=1;i<argc;i++){
  if(!strcmp(argv[i],"--simulate"))u.simulated=1;
  else if(!strcmp(argv[i],"--profile")&&i+1<argc)profile=argv[++i];
  else if(!strcmp(argv[i],"--state-dir")&&i+1<argc)state=argv[++i];
  else if(!strcmp(argv[i],"--self-test")&&i+1<argc)test=argv[++i];
  else if(!strcmp(argv[i],"--owned"))u.owned=1;
  else if(!strcmp(argv[i],"--observed-storage")&&i+2<argc){total=strtoull(argv[++i],NULL,10);available=strtoull(argv[++i],NULL,10);if(!total||available>total)return 2;}
  else {fprintf(stderr,"Unsupported native application argument\n");return 2;}
 }
#ifdef __QNXNTO__
 /* Compiling for QNX does not qualify factory display priority/registration. */
 fprintf(stderr,"QNX launch requires a qualified factory-priority and registration adapter.\n");return 3;
#endif
 u.app=profile&&strcmp(profile,"radio-only")?ss_app_create(u.simulated?SS_SIMULATED:SS_LIVE_READ_ONLY,profile):ss_app_create_apim(u.simulated?SS_SIMULATED:SS_LIVE_READ_ONLY);if(!u.app)return 2;
 if(state&&u.simulated){if(!ss_native_journal_open(&u.journal,state,u.app))note(&u,"Recovery files need review. Changes are disabled.");}
 if(total&&(!u.simulated||ss_app_storage_model(u.app,total,available)!=SS_COMPLETE))goto done;
 /* Ticks/delay are available without the optional SDL timer worker. No timer
  * callbacks are used; requiring that worker excluded single-context targets. */
 if(SDL_Init(SDL_INIT_VIDEO|SDL_INIT_EVENTS)<0){fprintf(stderr,"Native display unavailable: %s\n",SDL_GetError());goto done;}
 u.window=SDL_CreateWindow(u.simulated?"SyncScan - Native Application Simulation":"SyncScan",SDL_WINDOWPOS_CENTERED,SDL_WINDOWPOS_CENTERED,WIDTH,u.simulated?WINDOW_HEIGHT:HEIGHT,SDL_WINDOW_ALLOW_HIGHDPI);
 if(!u.window)goto done;
#ifdef SS_NATIVE_GLES2
 /* Explicit platform build choice; reuses the same UI and production engine.
  * Does not qualify QNX display priority or enable any physical operation. */
 SDL_SetHint(SDL_HINT_RENDER_DRIVER,"opengles2");
 SDL_SetHint(SDL_HINT_RENDER_BATCHING,"1");
 u.renderer=SDL_CreateRenderer(u.window,-1,SDL_RENDERER_ACCELERATED);
#else
 u.renderer=SDL_CreateRenderer(u.window,-1,SDL_RENDERER_SOFTWARE);
#endif
 if(!u.renderer)goto done;
#ifdef SS_NATIVE_GLES2
 /* Immutable glyph atlas reduces repeated vertex transfers, with the same
  * licensed font and actual SDL texture/shader rendering. No factory assets. */
 if(!font_texture(&u))goto done;
#endif
 SDL_RenderSetLogicalSize(u.renderer,WIDTH,u.simulated?WINDOW_HEIGHT:HEIGHT);memset(&platform,0,sizeof(platform));platform.context=&u;platform.render=render;platform.release_display=release_display;
 memset(&hooks,0,sizeof(hooks));hooks.context=&u;hooks.save=save_preferences;
 if(ss_runtime_boot(&u.runtime,u.app,platform,hooks,WIDTH,HEIGHT,0x53534e41)!=SS_COMPLETE)goto done;
 if(u.journal.healthy){uint8_t p[SS_RUNTIME_STATE];int fd=openat(u.journal.directory,"preferences.bin",O_RDONLY|O_NOFOLLOW);if(fd>=0){struct stat st;if(fstat(fd,&st)==0&&S_ISREG(st.st_mode)&&st.st_nlink==1&&st.st_size==SS_RUNTIME_STATE&&read(fd,p,sizeof(p))==(ssize_t)sizeof(p))(void)ss_runtime_restore(&u.runtime,p,sizeof(p));close(fd);}}
 if(ss_runtime_render(&u.runtime)!=SS_COMPLETE)goto done;
 if(test){result=self_test(&u,test)?0:1;goto done;}
 if(u.owned){int flags=fcntl(STDIN_FILENO,F_GETFL,0);if(flags<0||fcntl(STDIN_FILENO,F_SETFL,flags|O_NONBLOCK)<0)goto done;}
 next=SDL_GetTicks()+500;
 while(u.running){SDL_Event e;uint32_t now;int received=SDL_WaitEventTimeout(&e,100);if(received){event(&u,&e);while(SDL_PollEvent(&e))event(&u,&e);}
  if(u.owned){char c;ssize_t n=read(STDIN_FILENO,&c,1);if(n==0||(n<0&&errno!=EAGAIN&&errno!=EINTR)){u.running=0;break;}}
  now=SDL_GetTicks();if((int32_t)(now-next)>=0){size_t p;next=now+500;(void)ss_app_step(u.app,1);(void)ss_app_read_view(u.app,&u.view);
   for(p=0;p<4;p++)u.graph[p][u.graph_at]=(u.view.valid_pids&(1u<<p))?u.view.pid_values[p]:-1;
   u.graph_at=(u.graph_at+1)%60;if(u.graph_count<60)u.graph_count++;u.dirty=1;}
  if(u.dirty&&ss_runtime_render(&u.runtime)!=SS_COMPLETE){note(&u,"Display unavailable. The application is stopping.");break;}
 }
 result=0;
done:
 if(u.runtime.started)(void)ss_runtime_stop(&u.runtime);
 ss_native_journal_close(&u.journal);if(u.font)SDL_DestroyTexture(u.font);if(u.renderer)SDL_DestroyRenderer(u.renderer);if(u.window)SDL_DestroyWindow(u.window);SDL_Quit();ss_app_destroy(u.app);return result;
}
