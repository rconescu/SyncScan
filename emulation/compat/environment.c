/* Explicit guest vectors only. Never consult the Mac environment. */
char *getenv(const char *name){unsigned n=0,i;if(!name)return 0;while(n<128&&name[n]){if(name[n]=='=')return 0;n++;}if(!n||n==128)return 0;
 if(!initialized||!environ)return 0;
 for(i=0;i<64&&environ[i];i++)if(!strncmp(environ[i],name,n)&&environ[i][n]=='=')return environ[i]+n+1;return 0;
}
