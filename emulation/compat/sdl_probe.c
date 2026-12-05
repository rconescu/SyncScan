/* Owned integration client; pixels produced by unmodified SDL software renderer.
 * Never a factory screen or production application substitute. */
#include "SDL.h"
extern int write(int,const void *,unsigned);
int main(void){
 SDL_Window *w;SDL_Renderer *r;SDL_Rect rect={100,100,600,280};Uint64 start;
 if(SDL_Init(SDL_INIT_VIDEO|SDL_INIT_EVENTS)<0)goto fail;
 w=SDL_CreateWindow("Owned SDL compatibility client",0,0,800,480,0);if(!w)goto fail;
 r=SDL_CreateRenderer(w,-1,SDL_RENDERER_SOFTWARE);if(!r)goto fail;
 start=SDL_GetTicks64();SDL_Delay(5);if(SDL_GetTicks64()-start<5)goto fail;
 SDL_SetRenderDrawColor(r,20,40,80,255);SDL_RenderClear(r);
 SDL_SetRenderDrawColor(r,40,160,80,255);if(SDL_RenderFillRect(r,&rect))goto fail;
 SDL_RenderPresent(r);{const char message[]="SS_SDL_ACTUAL_SOFTWARE_RENDERER_PRESENTED\n";write(1,message,sizeof(message)-1);}
 SDL_Delay(2000);SDL_DestroyRenderer(r);SDL_DestroyWindow(w);SDL_Quit();return 0;
fail:
 write(1,SDL_GetError(),SDL_strlen(SDL_GetError()));return 1;
}
