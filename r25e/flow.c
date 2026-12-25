#define _GNU_SOURCE
#include <stdint.h>
#include <stddef.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <fcntl.h>
#include <unistd.h>
#include <sys/mman.h>
#include <sys/wait.h>
#include <sys/syscall.h>
#define M 1048576u
#define BLOB(x) extern const unsigned char _binary_##x##_bin_start[],_binary_##x##_bin_end[]
BLOB(link);BLOB(inspect);BLOB(patch);BLOB(receiver);BLOB(sha256);BLOB(writer);
#define PTR(x) _binary_##x##_bin_start
#define LEN(x) ((size_t)(_binary_##x##_bin_end-PTR(x)))
static unsigned char input[7*M],lay[M+8192],old[M+1],updated[M+1],received[M+1],report[81];
static const char path[]=".pzflow-received";
static uint32_t u32(const unsigned char*p){uint32_t x;memcpy(&x,p,4);return x;}
static void put(unsigned char*p,uint32_t x){memcpy(p,&x,4);}
static int sha(const void*p,size_t n,void*d){return ((int(*)(const void*,size_t,void*))(uintptr_t)PTR(sha256))(p,n,d);}
static ssize_t readall(int fd,void *p,size_t cap){size_t n=0;while(n<cap){ssize_t k=read(fd,(char*)p+n,cap-n);if(k<0&&errno==EINTR)continue;if(k<0)return -1;if(!k)return (ssize_t)n;n+=(size_t)k;}return -2;}
static int writeall(int fd,const void*p,size_t n){while(n){ssize_t k=write(fd,p,n);if(k<0&&errno==EINTR)continue;if(k<=0)return -1;p=(const char*)p+k;n-=(size_t)k;}return 0;}
static ssize_t stage(const unsigned char*tool,size_t ts,const void*in,size_t n,void*out,size_t cap){
 int f[3]={-1,-1,-1};ssize_t ret=-1;
 for(int i=0;i<3;i++){f[i]=memfd_create("pzflow",MFD_CLOEXEC|MFD_ALLOW_SEALING);if(f[i]<0)goto end;}
 if(writeall(f[0],tool,ts)||fcntl(f[0],F_ADD_SEALS,15)<0||writeall(f[1],in,n)||lseek(f[1],0,SEEK_SET)<0)goto end;
 pid_t pid=fork();if(pid<0)goto end;
 if(pid==0){if(dup2(f[1],0)<0||dup2(f[2],1)<0)_exit(127);char*const args[]={"pzflow",out?NULL:(char*)path,NULL};syscall(SYS_execveat,f[0],"",args,NULL,AT_EMPTY_PATH);_exit(127);}
 int status;pid_t got;do{got=waitpid(pid,&status,0);}while(got<0&&errno==EINTR);
 if(got<0||status)goto end;
 if(!out)ret=0;else if(lseek(f[2],0,SEEK_SET)>=0)ret=readall(f[2],out,cap+1);
 end:for(int i=0;i<3;i++)if(f[i]>=0)close(f[i]);return ret;
}
#define STAGE(x,in,n,out,cap) stage(PTR(x),LEN(x),in,n,out,cap)
int main(int argc,char**argv){
 (void)argv;if(argc!=1)return 1;for(int i=0;i<3;i++)if(fcntl(i,F_GETFD)<0)return 3;
 ssize_t scanned=readall(0,input,sizeof input);if(scanned==-2)return 2;if(scanned<0)return 3;size_t total=(size_t)scanned;
 if(total<32||memcmp(input,"PZFLOW1\0",8))return 2;
 uint32_t n=u32(input+8),r=u32(input+12),pl=u32(input+24),rl=u32(input+28);
 if(!n||n>32||r>256||pl<88||pl>2101336||!rl||rl>3*M)return 2;
 size_t pos=32+56*n+24*r,lp=32+16*n+24*r,count=0;if(pos>total)return 2;
 memcpy(lay,"PZLAY02\0",8);memcpy(lay+8,input+8,16);put(lay+28,0);memcpy(lay+32+16*n,input+32+56*n,24*r);
 for(uint32_t i=0;i<n;i++){
  unsigned char*d=input+32+56*i;uint32_t id=u32(d),v=u32(d+4),fs=u32(d+8),ms=u32(d+12),k=u32(d+20);const unsigned char*p;
  if(!id){if(v||fs>total-pos)return 2;p=input+pos;pos+=fs;}
  else{size_t len;if(id==1){p=PTR(sha256);len=LEN(sha256);}else if(id==2){p=PTR(writer);len=LEN(writer);}else return 2;if(v!=1||fs!=len||ms!=len||k)return 2;}
  if(fs>M-count)return 2;
  unsigned char hash[32];if(sha(p,fs,hash))return 3;if(memcmp(hash,d+24,32))return 4;memcpy(lay+32+16*i,d+8,16);memcpy(lay+lp,p,fs);lp+=fs;count+=fs;
 }
 put(lay+24,(uint32_t)count);if(pos+pl+rl!=total)return 2;
 ssize_t os=STAGE(link,lay,lp,old,M);if(os<0)return 5;if(STAGE(inspect,old,os,report,80)!=80)return 6;
 const unsigned char*q=input+pos;ssize_t ns=STAGE(patch,q,pl,updated,M);if(ns<0)return 7;
 if(u32(q+8)!=(size_t)os||memcmp(q+88+16*u32(q+16),old,(size_t)os))return 7;
 if(STAGE(inspect,updated,ns,report,80)!=80)return 6;
 if(STAGE(receiver,q+pl,rl,NULL,0)<0)return 8;
 int fd=open(path,O_RDONLY|O_NOFOLLOW);if(fd<0)return 8;ssize_t size=readall(fd,received,sizeof received);close(fd);if(unlink(path)<0||size!=ns||memcmp(received,updated,(size_t)ns))return 8;
 return writeall(1,updated,(size_t)ns)?3:0;
}
