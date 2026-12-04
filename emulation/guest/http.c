/* Fixed read-only test export service, confined to a disposable reference guest. */
#include <sys/socket.h>
#include <sys/stat.h>
#include <sys/time.h>
#include <netinet/in.h>
#include <unistd.h>
#include <stdio.h>
#include <string.h>
#include <fcntl.h>
int main(void) {
    int server=socket(AF_INET,SOCK_STREAM,0),enabled=1;
    struct sockaddr_in address; memset(&address,0,sizeof(address));
    address.sin_family=AF_INET;address.sin_port=htons(8080);address.sin_addr.s_addr=0;
    if(server<0)return 1;
    setsockopt(server,SOL_SOCKET,SO_REUSEADDR,&enabled,sizeof(enabled));
    if(bind(server,(struct sockaddr *)&address,sizeof(address)) || listen(server,4))return 2;
    for(;;){
        char request[512],path[128],response[128],body[65536];
        int client=accept(server,NULL,NULL),file;ssize_t size;size_t sent=0;
        const char *names[]={"network.txt","probe.json","native.json","application.json","endurance.json","offline-package.json","native-acceptance.json","radio-entry.json"};unsigned i,count=(unsigned)(sizeof(names)/sizeof(names[0]));
        struct timeval timeout={5,0};struct stat info;
        if(client<0)continue;
        setsockopt(client,SOL_SOCKET,SO_RCVTIMEO,&timeout,sizeof(timeout));
        size=read(client,request,sizeof(request)-1);
        if(size<1){close(client);continue;}request[size]=0;
        for(i=0;i<count;i++){char prefix[80];snprintf(prefix,sizeof(prefix),"GET /%s HTTP/",names[i]);if(strncmp(request,prefix,strlen(prefix))==0)break;}
        if(i==count){close(client);continue;}
        snprintf(path,sizeof(path),"/srv/http/%s",names[i]);file=open(path,O_RDONLY|O_NOFOLLOW);
        if(file<0 || fstat(file,&info) || !S_ISREG(info.st_mode) || info.st_size>(off_t)sizeof(body)){if(file>=0)close(file);close(client);continue;}
        size=read(file,body,sizeof(body));close(file);
        if(size<0){close(client);continue;}
        snprintf(response,sizeof(response),"HTTP/1.0 200 OK\r\nContent-Length: %ld\r\nConnection: close\r\n\r\n",(long)size);
        (void)write(client,response,strlen(response));
        while(sent<(size_t)size){ssize_t n=write(client,body+sent,(size_t)size-sent);if(n<=0)break;sent+=(size_t)n;}
        close(client);
    }
}
