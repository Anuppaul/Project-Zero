/* Optimized conventional comparison only. No native bytes generated from C. */
#define _GNU_SOURCE
#include <stdint.h>
#include <unistd.h>
#include <sys/socket.h>
#include <arpa/inet.h>
#include <errno.h>
#include <string.h>
#include <stdlib.h>
#include <poll.h>
#include <time.h>
static int64_t now(void) {
    struct timespec t;if(clock_gettime(CLOCK_MONOTONIC,&t))return -1;
    return (int64_t)t.tv_sec*1000000000+t.tv_nsec;
}
static int64_t remaining(int64_t dl) {
    int64_t t=now();return t<0||t>=dl?-1:dl-t;
}
static int64_t start(void) {int64_t t=now();return t<0?-1:t+1000000000;}
static int waitfd(int fd,short ev,int64_t dl) {
    struct pollfd p={fd,ev,0};
    for(;;){int64_t n=remaining(dl);if(n<0)return -1;
        int r=poll(&p,1,(int)((n+999999)/1000000));
        if(r<0&&errno==EINTR)continue;
        return r>0?0:-1;}
}
static int port(const char *s) {
    unsigned v=0;for(;*s;s++){unsigned d=(unsigned char)*s-'0';if(d>9)return -1;
    v=v*10+d;if(v>65535)return -1;}return v>=1024?(int)v:-1;
}
static int opening(int p,int server,int64_t dl) {
    int fd=socket(AF_INET,SOCK_STREAM|SOCK_CLOEXEC|SOCK_NONBLOCK,0);if(fd<0)return -1;
    struct sockaddr_in a={.sin_family=AF_INET,.sin_port=htons(p),.sin_addr={htonl(INADDR_LOOPBACK)}};
    if(server){if(bind(fd,(void*)&a,sizeof a)||listen(fd,1))goto bad;}
    else if(connect(fd,(void*)&a,sizeof a)){
        if(errno!=EINPROGRESS&&errno!=EINTR)goto bad;
        if(waitfd(fd,POLLOUT,dl))goto bad;
        int err=0;socklen_t len=sizeof err;
        if(getsockopt(fd,SOL_SOCKET,SO_ERROR,&err,&len)||err)goto bad;
    }return fd;
bad:close(fd);return -1;
}
static int peer(int fd) {
    struct sockaddr_in a; socklen_t n=sizeof a;
    return getpeername(fd,(void*)&a,&n)||n!=sizeof a||a.sin_family!=AF_INET||
           a.sin_addr.s_addr!=htonl(INADDR_LOOPBACK)?-1:0;
}
static const unsigned char req[8]={'P','Z','T','X',1,1,0,0};
static const unsigned char rep[8]={'P','Z','T','X',1,2,0,0};
static int accepting(int fd,int64_t dl) {
    while(remaining(dl)>0){int n=accept4(fd,0,0,SOCK_CLOEXEC|SOCK_NONBLOCK);if(n>=0)return n;
        if(errno==EINTR)continue;
        if(errno!=EAGAIN||waitfd(fd,POLLIN,dl))break;}
    return -1;
}
static int span(int fd,unsigned char *p,size_t n,int mode,int64_t dl) {
    for(;;){if(remaining(dl)<0)return -1;if(!n)return 0;
        ssize_t k=mode==1?send(fd,p,n,MSG_NOSIGNAL):read(fd,p,n);
        if(k<0){if(errno==EINTR)continue;if(errno==EAGAIN&&!waitfd(fd,mode==1?POLLOUT:POLLIN,dl))continue;return -1;}
        if(mode==2)return k==0&&remaining(dl)>0?0:-1;
        if(!k)return -1;p+=k;n-=k;
    }
}
static int eof(int fd,int64_t dl){unsigned char b;return span(fd,&b,1,2,dl);}
static int local_write(int fd,const unsigned char*p,size_t n){while(n){ssize_t k=write(fd,p,n);if(k<0&&errno==EINTR)continue;if(k<=0)return -1;p+=k;n-=k;}return 0;}
static int collect(unsigned char *p,int cap) {
    int n=0;while(n<cap){ssize_t k=read(0,p+n,cap-n);if(k<0&&errno==EINTR)continue;if(k<0)return -1;if(!k)return n;n+=k;}return -1;
}
static uint64_t digest(const unsigned char*p,int n){uint64_t h=UINT64_C(14695981039346656037);for(int i=0;i<n;i++){h^=p[i];h*=UINT64_C(1099511628211);}return h;}
static void response(unsigned char*out,uint32_t n,uint64_t h){n=htonl(n);memcpy(out,&n,4);for(int i=0;i<8;i++)out[4+i]=h>>(56-8*i);}
int main(int argc,char **argv) {
    if(argc!=2)return 1;int p=port(argv[1]);if(p<0)return 1;
    unsigned char buf[4109],res[20],want[20];int fd,n;uint32_t len;int64_t dl;
#ifdef SERVER
    int listener=opening(p,1,0);if(listener<0)return 1;
    dl=start();if(dl<0||local_write(1,(unsigned char*)"READY\n",6))return 1;
    fd=accepting(listener,dl);if(fd<0||peer(fd)||span(fd,buf,12,0,dl)||memcmp(buf,req,8))return 1;
    memcpy(&len,buf+8,4);len=ntohl(len);if(len>4096)return 1;n=len;
    if(span(fd,buf+12,n,0,dl)||eof(fd,dl))return 1;
    memcpy(res,rep,8);response(res+8,n,digest(buf+12,n));return span(fd,res,20,1,dl)!=0;
#else
    n=collect(buf+12,4097);if(n<0)return 1;
    memcpy(want,rep,8);response(want+8,n,digest(buf+12,n));len=htonl(n);memcpy(buf,req,8);memcpy(buf+8,&len,4);
    dl=start();if(dl<0)return 1;fd=opening(p,0,dl);if(fd<0||peer(fd))return 1;
    if(span(fd,buf,n+12,1,dl)||shutdown(fd,SHUT_WR)||span(fd,res,20,0,dl)||memcmp(res,want,20)||eof(fd,dl))return 1;
    return local_write(1,res+8,12)!=0;
#endif
}
