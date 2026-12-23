/* Conventional comparator only. Same v1 context contract and protocol. */
#include "../r22d/baseline.c"
#include <sys/mman.h>
#include <limits.h>
#include <stdlib.h>
#define MAX 1048576
struct frame { uint32_t magic,kind; uint64_t length,digest; };
_Static_assert(sizeof(struct frame)==24,"wire layout");
static int parsefd(const char *s){
 unsigned long v=0;unsigned n=0;
 while(*s){if(++n>10||*s<'0'||*s>'9')return -1;v=v*10+*s++-'0';if(v>INT_MAX)return -1;}
 return n&&v>=3?(int)v:-1;
}
static uint64_t digest(const unsigned char *p,size_t n){uint64_t h=14695981039346656037ULL;for(size_t i=0;i<n;i++)h=(h^p[i])*1099511628211ULL;return h;}
static int write_all(const unsigned char *p,size_t n){while(n){ssize_t k=write(1,p,n);if(k<0&&errno==EINTR)continue;if(k<=0)return -1;p+=k;n-=k;}return 0;}
static int chunks(struct ctx*c,unsigned char*p,size_t n,int sendmode){while(n){size_t k=n>4096?4096:n;if(sendmode?transmit(c,p,k):receive(c,p,k))return -1;p+=k;n-=k;}return 0;}
static int valid(const struct frame*f,unsigned kind){return f->magic==0x31455a50&&f->kind==kind;}
int main(int argc,char **argv){
 if(argc!=2)return 1;int fd=parsefd(argv[1]);if(fd<3)return 1;
 unsigned char *p=mmap(NULL,MAX+1,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);if(p==MAP_FAILED)return 1;
 struct ctx c;struct frame f;size_t n=0;uint64_t h;
#ifdef CLIENT
 while(1){ssize_t k=read(0,p+n,MAX+1-n);if(k<0&&errno==EINTR)continue;if(k<0)return 1;if(!k)break;n+=k;if(n>MAX)return 1;}
 h=digest(p,n);
 if(init(&c,32,1,fd,0))return 1;
 f=(struct frame){0x31455a50,0x0101,n,0};
 if(transmit(&c,&f,16)||chunks(&c,p,n,1)||shutdown(fd,SHUT_WR)||receive(&c,&f,24)||!valid(&f,0x0201)||f.length!=n||f.digest!=h||end(&c)||write_all((unsigned char*)&f,24))return 1;
#else
 if(init(&c,32,1,fd,0)||receive(&c,&f,16)||!valid(&f,0x0101)||f.length>MAX)return 1;
 n=f.length;if(chunks(&c,p,n,0)||end(&c))return 1;
 h=digest(p,n);if(write_all(p,n))return 1;
 f=(struct frame){0x31455a50,0x0201,n,h};
 if(transmit(&c,&f,24)||shutdown(fd,SHUT_WR))return 1;
#endif
 return 0;
}
