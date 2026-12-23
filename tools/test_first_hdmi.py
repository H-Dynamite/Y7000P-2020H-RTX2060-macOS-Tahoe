#!/usr/bin/env python3
"""Compile the patched detection, retry and activation logic with mock hardware. No kext loading."""
from pathlib import Path
import subprocess, sys, tempfile

root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
fb = root / "kexts/NVRMFB/fb"
source = (fb / "nvrm-fb.cpp").read_text(encoding="utf-8")
start = source.index("static bool firstHDMIEdidOK(")
end = source.index("void NVRMNVDAFramebuffer::hotplugFire(", start)
hook = source.index("        if (known && kdpy == 0", end)
finish = source.index("        if (known) {", hook)
cpp = r'''
#include <cassert>
#include <cstring>
#include <cstdio>
#include "nvrmfb_scanout_reserve.h"
using NvU8=unsigned char; using NvU32=unsigned; using NvBool=bool; using IOReturn=int;
constexpr bool NV_FALSE=false, NV_TRUE=true;
constexpr unsigned NVKMS_KAPI_EDID_BUFFER_SIZE=512,kModeId=1,kMillisecondScale=1;
constexpr int kIOReturnSuccess=0;
#define FBLOG(...) ((void)0)
#define nvu_copy std::memcpy
int OSAddAtomic(int,int *n){return *n;}
void clock_interval_to_deadline(int,int,int *d){*d=1;}
struct NvKmsKapiDynamicDisplayParams {
  unsigned handle=0x400; bool connected=true,overrideEdid=false,vrrSupported=false;
  struct { NvU8 buffer[512]={}; unsigned bufferSize=256; } edid;
};
struct NvKmsKapiStaticDisplayInfo {
  bool internal=false,isDpMST=false; unsigned connectorHandle=3,headMask=15;
};
struct NvKmsKapiDisplayMode {
  struct { unsigned hVisible=1920,vVisible=1080,hTotal=2200,vTotal=1125,pixelClockHz=148500000,refreshRate=60000;
           struct {bool interlaced=false,doubleScan=false;} flags; } timings;
};
struct KMS {
  NvKmsKapiStaticDisplayInfo info; NvKmsKapiDisplayMode mode;
  bool valid=true; unsigned type=0x800;
  bool getStaticDisplayInfo(int,unsigned,NvKmsKapiStaticDisplayInfo *out){*out=info;return true;}
  int getDisplayMode(int,unsigned,unsigned i,NvKmsKapiDisplayMode *out,bool *v,bool *p){
    if(i>1)return -1;
    *out=mode; *v=valid; *p=i==0;
    if(!i)out->timings.refreshRate=75000;
    return 1;
  }
} kms;
unsigned nvrmQueryHdaConnectorType(KMS *k,int,unsigned){return k->type;}
struct { unsigned handle=0x400,headMask=0,connector=0,hdaConnectorType=0,edidSize=0;
         bool connected=false,vrr=false; NvU8 edid[512]={}; } gDpy[1];
unsigned gHeadsTaken=0; int gNDpy=1;
struct NVRMNVDAFramebuffer;
NVRMNVDAFramebuffer *gFBs[1];
struct NVRMNVDAFramebuffer {
 bool fFirstHDMI=true,fFirstReady=true,fSubmissionFaulted=false,fOwnsHead=false,fDpyLost=true;
 bool fHaveKmsMode=false,fBootInDT=false,fVrrSupported=false,ready=true,fault=false;
 unsigned fIndex=0,fNumHeads=4,fHead=0,fDisplay=0,fConnector=0,fPitchAlign=256,fSenseRetries=0;
 unsigned fBootW=0,fBootH=0,fBootPitch=0,fW=1920,fH=1080,fPitch=7680;
 unsigned long long fMemBytes=nvrmfb_scanout_bytes(1920,1080,256);
 int fStopping=0,fDev=0,fNDT=0,fBlackLutDeadline=0,result=0,calls=0,edidSize=0,retained=0;
 KMS *fKms=&kms; NvKmsKapiDisplayMode fBootMode,fKmsMode,fMode;
 bool rmGpuReady(){return ready;}
 bool vrrAllowed(){return false;}
 int switchMode(unsigned,const NvKmsKapiDisplayMode &m,int w,int h,int){
   assert(fOwnsHead && fDpyLost && !gDpy[0].connected && w==1920 && h==1080);
   assert(m.timings.refreshRate==60000 && (gHeadsTaken&(1u<<fHead)));
   calls++; fSubmissionFaulted=fault; if(!result) fMode=m; return result;
 }
 void takeEdid(const NvU8*,unsigned n){edidSize=n;}
 void publishTimingCaps(){} void publishStartupTiming(){}
 void setProperty(const char*,unsigned long long,int){}
 NVRMNVDAFramebuffer *getProvider(){return this;}
 void retain(){retained++;}
 bool activateFirstHDMI(const NvKmsKapiDynamicDisplayParams &);
};
''' + source[start:end] + r'''
int kicks=0;
void hotplugKick(){kicks++;}
int scan(NVRMNVDAFramebuffer *me,NvKmsKapiDynamicDisplayParams *dd,bool dynOk=true){
 bool known=true,sl=true; int kdpy=0;
 NVRMNVDAFramebuffer *notify[16]; unsigned nnotify=0;
 do{
''' + source[hook:finish] + r'''
 }while(false);
 assert(nnotify==0 || (nnotify==1 && notify[0]==me && !me->fDpyLost));
 return nnotify;
}
using UInt32=unsigned; using UInt8=NvU8;
struct OSData {
 UInt8 raw[2];
 unsigned getLength(){return 2;}
 UInt8 *getBytesNoCopy(){return raw;}
};
struct IOService {
 OSData device{{0x15,0x1f}},vendor{{0xde,0x10}};
 bool metaCast(const char*) {return true;}
 IOService *getProvider(){return nullptr;}
 OSData *getProperty(const char *name){return !strcmp(name,"device-id")?&device:&vendor;}
} pciDevice;
#define OSDynamicCast(t,p) (p)
unsigned arg=0,reset=4,group=0,version_major=25;
bool PE_parse_boot_argn(const char *k, unsigned *out, unsigned){
 *out=!strcmp(k,"nvfbfirst")?arg:(!strcmp(k,"gfxrst")?reset:group);return *out!=0;
}
bool nvrmCheckedPitch(unsigned w,unsigned a,unsigned *p){*p=(w*4+a-1)&~(a-1);return a!=0;}
void nvu_zero(void *p,unsigned n){std::memset(p,0,n);}
struct Boot {
 IOService *provider=&pciDevice,*fFirstPCI=nullptr;
 bool fFirstHDMI=false,fDpyLost=false,fHotplugBorn=false,fConnectNotify=true;
 bool intel=true,alloc=true,blank400=true;
 unsigned fIndex=0,fNumHeads=4,fW=0,fH=0,fPitch=0,fPitchAlign=0,pitchAlign=256;
 unsigned fRasterW=0,fRasterMaxW=0,fScalerMaxW=0,fRasterH=0,fScalerMaxH=0,gNDpyBoot=0;
 unsigned long long fSize=0,fAllocSize=0,fModesAllocSize=0;
 NvKmsKapiDisplayMode fMode;
 bool proxyFind(IOService*){return intel;}
 bool initAperture(unsigned){return alloc;}
 bool reserve(){
''' + source[source.index("    // Opt-in only: Tahoe"):source.index('    FBLOG("BAR1 metadata:')] + source[source.index('    if (fFirstPCI &&'):source.index('    if (gNDpy <= 0 || fIndex')] + r'''
  return false;
 }
};
void testBoot(){
 gNDpy=0;assert(!Boot{}.reserve());
 arg=0x800;assert(!Boot{}.reserve());arg=0x400;
 group=1;assert(!Boot{}.reserve());group=0;
 reset=1;assert(!Boot{}.reserve());reset=4;
 version_major=24;assert(!Boot{}.reserve());version_major=25;
 pciDevice.vendor.raw[0]=1;assert(!Boot{}.reserve());pciDevice.vendor.raw[0]=0xde;
 pciDevice.device.raw[0]=1;assert(!Boot{}.reserve());pciDevice.device.raw[0]=0x15;
 Boot b;b.blank400=false;assert(!b.reserve());b.blank400=true;
 b.intel=false;assert(!b.reserve());b.intel=true;
 b.gNDpyBoot=1;assert(!b.reserve());b.gNDpyBoot=0;
 b.alloc=false;assert(!b.reserve() && gNDpy==0);b.alloc=true;
 gNDpy=1;assert(!b.reserve());gNDpy=0;
 assert(b.reserve() && b.fFirstHDMI && b.fDpyLost && !gDpy[0].connected);
 assert(gNDpy==1 && gDpy[0].handle==0x400 && gHeadsTaken==0);
 puts("PASS boot: opt-in, OS, PCI, console, detached port, allocation, offline reservation");
}

int main(){
 testBoot();
 NVRMNVDAFramebuffer f; gFBs[0]=&f; NvKmsKapiDynamicDisplayParams d;
 auto *e=d.edid.buffer; memset(e+1,255,6); e[126]=1;e[127]=5;e[128]=2;e[255]=254;
 assert(firstHDMIEdidOK(e,256));
 assert(!firstHDMIEdidOK(nullptr,256) && !firstHDMIEdidOK(e,128) && !firstHDMIEdidOK(e,513));
 e[255]--;assert(!f.activateFirstHDMI(d));e[255]++;
 e[0]=1;e[127]--;assert(!f.activateFirstHDMI(d));e[0]=0;e[127]++;
 d.overrideEdid=true;assert(!f.activateFirstHDMI(d));d.overrideEdid=false;
 d.handle=0x200;assert(!f.activateFirstHDMI(d));d.handle=0x400;
 kms.type=0x400;assert(!f.activateFirstHDMI(d));kms.type=0x800;
 kms.info.connectorHandle=2;assert(!f.activateFirstHDMI(d));kms.info.connectorHandle=3;
 kms.info.internal=true;assert(!f.activateFirstHDMI(d));kms.info.internal=false;
 f.fFirstReady=false;assert(!scan(&f,&d));f.fFirstReady=true;
 assert(!scan(&f,&d,false) && !f.fSenseRetries);
 f.fStopping=1;assert(!f.activateFirstHDMI(d));f.fStopping=0;
 f.ready=false;assert(!f.activateFirstHDMI(d));f.ready=true;
 f.fNumHeads=32;assert(!f.activateFirstHDMI(d));f.fNumHeads=4;
 gHeadsTaken=15;assert(!f.activateFirstHDMI(d));gHeadsTaken=1;
 kms.valid=false;assert(!f.activateFirstHDMI(d));kms.valid=true;
 kms.mode.timings.refreshRate=75000;assert(!f.activateFirstHDMI(d));kms.mode.timings.refreshRate=60000;
 kms.mode.timings.flags.interlaced=true;assert(!f.activateFirstHDMI(d));kms.mode.timings.flags.interlaced=false;
 f.fMemBytes=4096;assert(!f.activateFirstHDMI(d));f.fMemBytes=nvrmfb_scanout_bytes(1920,1080,256);
 assert(!f.calls && !f.fOwnsHead && f.fDpyLost);
 f.result=1; for(int i=0;i<8;i++)assert(!scan(&f,&d));
 assert(f.calls==3 && kicks==2 && !f.retained && !f.fOwnsHead && gHeadsTaken==1 && f.fDpyLost && !f.fDisplay);
 d.connected=false;assert(!scan(&f,&d) && !f.fSenseRetries);d.connected=true;
 f.result=0;assert(scan(&f,&d)==1 && f.fHead==1 && gHeadsTaken==3 && f.fOwnsHead && f.fDisplay==0x400);
 assert(!f.fFirstHDMI && !f.fDpyLost && gDpy[0].connected && f.edidSize==256 && f.fHaveKmsMode);
 assert(!scan(&f,&d) && f.retained==1 && f.calls==4);
 NVRMNVDAFramebuffer lost; gFBs[0]=&lost; gDpy[0].connected=false; gHeadsTaken=0;
 lost.result=1;lost.fault=true;assert(!scan(&lost,&d) && !scan(&lost,&d));
 assert(lost.calls==1 && lost.fOwnsHead && gHeadsTaken==1 && !lost.retained && lost.fDpyLost);
 puts("PASS first HDMI: rejection, bounds, retries, unplug reset, activation, duplicate, lost completion");
}
'''
with tempfile.TemporaryDirectory() as d:
    src = Path(d)/"mock.cpp"
    src.write_text(cpp,encoding="utf-8")
    exe = Path(d)/"mock"
    subprocess.run(["clang++","-std=c++17","-Wall","-Wextra","-Werror","-I",str(fb),str(src),"-o",str(exe)],check=True)
    subprocess.run([str(exe)],check=True,timeout=15)
