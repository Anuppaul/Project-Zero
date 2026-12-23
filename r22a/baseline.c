/* Conventional comparison ONLY. Native binaries use literal opcodes. */
#define _POSIX_C_SOURCE 200809L
#include <stdint.h>
#include <unistd.h>
#include <sys/socket.h>
#include <sys/time.h>
#include <arpa/inet.h>
#include <errno.h>
#include <string.h>
#include <stdlib.h>
static int port(const char *s) {
    unsigned v=0;
    for (;*s;s++) { unsigned d=(unsigned char)*s-'0'; if(d>9)return -1;
        v=v*10+d;if(v>65535)return -1; }
    return v>=1024?(int)v:-1;
}
static int times(int fd) {
    struct timeval t={1,0};
    return setsockopt(fd,SOL_SOCKET,SO_RCVTIMEO,&t,sizeof t) ||
        setsockopt(fd,SOL_SOCKET,SO_SNDTIMEO,&t,sizeof t);
}
static int opening(int p,int server) {
    int fd=socket(AF_INET,SOCK_STREAM|SOCK_CLOEXEC,0);
    if(fd<0)return -1;
    struct sockaddr_in a={.sin_family=AF_INET,.sin_port=htons(p),.sin_addr={htonl(INADDR_LOOPBACK)}};
    if(times(fd)||(server?(bind(fd,(void*)&a,sizeof a)||listen(fd,1)):connect(fd,(void*)&a,sizeof a))) {
        close(fd);return -1;
    }return fd;
}
static int span(int fd,unsigned char *p,size_t n,int mode) {
    while(n) { ssize_t k= mode==0?read(fd,p,n):mode==1?write(fd,p,n):send(fd,p,n,MSG_NOSIGNAL);
        if(k<0&&errno==EINTR)continue;
        if(k<=0)return -1;
        p+=k;n-=k;
    }return 0;
}
static int eof(int fd) {
    unsigned char b;ssize_t k;
    do{k=read(fd,&b,1);}while(k<0&&errno==EINTR);return k!=0;
}
static int collect(unsigned char *p,int cap) {
    int n=0;while(n<cap) {ssize_t k=read(0,p+n,cap-n);if(k<0&&errno==EINTR)continue;
        if(k<0)return -1;if(!k)return n;n+=k;}return -1;
}
static uint64_t digest(const unsigned char *p,int n) {
    uint64_t h=UINT64_C(14695981039346656037);
    for(int i=0;i<n;i++){h^=p[i];h*=UINT64_C(1099511628211);}return h;
}
static void response(unsigned char *out,uint32_t n,uint64_t h) {
    n=htonl(n);memcpy(out,&n,4);for(int i=0;i<8;i++)out[4+i]=h>>(56-8*i);
}
int main(int argc,char **argv) {
    if(argc!=2)return 1;int p=port(argv[1]);if(p<0)return 1;
    unsigned char buf[4101],res[12],want[12];int fd,n;uint32_t len;
#ifdef SERVER
    int listener=opening(p,1);if(listener<0)return 1;
    unsigned char ready[]="READY\n";if(span(1,ready,6,1))return 1;
    do{fd=accept(listener,0,0);}while(fd<0&&errno==EINTR);
    if(fd<0||times(fd)||span(fd,buf,4,0))return 1;
    memcpy(&len,buf,4);len=ntohl(len);if(len>4096)return 1;n=len;
    if(span(fd,buf+4,n,0)||eof(fd))return 1;
    response(res,n,digest(buf+4,n));return span(fd,res,12,2)!=0;
#else
    n=collect(buf+4,4097);if(n<0)return 1;
    response(want,n,digest(buf+4,n));len=htonl(n);memcpy(buf,&len,4);
    fd=opening(p,0);if(fd<0)return 1;
    if(span(fd,buf,n+4,2)||shutdown(fd,SHUT_WR)||span(fd,res,12,0)||memcmp(res,want,12)||eof(fd))return 1;
    return span(1,res,12,1)!=0;
#endif
}
