#include <jni.h>
#include <cstdint>
#include <cstring>
#include <vector>
#include <string>
#include <algorithm>
#include "libretro.h"

// All calls originate on the Activity UI thread. Core callbacks never call Java.
static std::vector<uint8_t> rom;
static std::vector<int16_t> audio;
static std::vector<jint> video(256*240, static_cast<jint>(0xff000000));
static std::string systemDir;
static unsigned keys=0;
static enum retro_pixel_format format=RETRO_PIXEL_FORMAT_0RGB1555;
static bool initialized=false, loaded=false;
static double sampleRate=48000;
static bool environment(unsigned cmd,void *data){
    switch(cmd){
        case RETRO_ENVIRONMENT_GET_SYSTEM_DIRECTORY:
        case RETRO_ENVIRONMENT_GET_SAVE_DIRECTORY:
            *static_cast<const char **>(data)=systemDir.c_str(); return true;
        case RETRO_ENVIRONMENT_SET_PIXEL_FORMAT:
            format=*static_cast<retro_pixel_format *>(data);
            return format==RETRO_PIXEL_FORMAT_XRGB8888 || format==RETRO_PIXEL_FORMAT_RGB565 || format==RETRO_PIXEL_FORMAT_0RGB1555;
        case RETRO_ENVIRONMENT_GET_VARIABLE:{
            auto *v=static_cast<retro_variable *>(data);
            if(!strcmp(v->key,"nestopia_favored_system")){v->value="pal";return true;}
            v->value=nullptr;return false;
        }
        case RETRO_ENVIRONMENT_GET_VARIABLE_UPDATE:
            *static_cast<bool *>(data)=false;return true;
        case RETRO_ENVIRONMENT_SET_VARIABLES:
        case RETRO_ENVIRONMENT_SET_INPUT_DESCRIPTORS:
        case RETRO_ENVIRONMENT_SET_CONTROLLER_INFO:
        case RETRO_ENVIRONMENT_SET_GEOMETRY:
        case RETRO_ENVIRONMENT_SET_SUPPORT_NO_GAME:
            return true;
        case RETRO_ENVIRONMENT_GET_CAN_DUPE:
            *static_cast<bool *>(data)=true;return true;
        default:return false;
    }
}
static void frame(const void *p,unsigned w,unsigned h,size_t pitch){
    if(!p||w!=256||h!=240)return;
    const unsigned bpp=format==RETRO_PIXEL_FORMAT_XRGB8888?4:2;
    if(pitch<w*bpp)return;
    const auto *src=static_cast<const uint8_t *>(p);
    for(unsigned y=0;y<h;y++)for(unsigned x=0;x<w;x++){
        const auto *pixel=src+y*pitch+x*bpp;
        uint32_t v=0;
        if(bpp==4){memcpy(&v,pixel,4);v|=0xff000000u;}
        else {
            uint16_t z;memcpy(&z,pixel,2);
            const unsigned rr=(z>>(format==RETRO_PIXEL_FORMAT_RGB565?11:10))&31;
            const unsigned gg=(z>>5)&(format==RETRO_PIXEL_FORMAT_RGB565?63:31);
            const unsigned bb=z&31;
            const unsigned gmax=format==RETRO_PIXEL_FORMAT_RGB565?63:31;
            v=0xff000000u|((rr*255/31)<<16)|((gg*255/gmax)<<8)|(bb*255/31);
        }
        video[y*256+x]=static_cast<jint>(v);
    }
}
static void sample(int16_t l,int16_t r){
    if(audio.size()+2<=16384){audio.push_back(l);audio.push_back(r);}
}
static size_t batch(const int16_t *p,size_t n){
    if(n<=8192 && n*2<=16384-audio.size())audio.insert(audio.end(),p,p+n*2);
    return n;
}
static void poll(){}
static int16_t input(unsigned port,unsigned device,unsigned index,unsigned id){
    return port==0 && device==RETRO_DEVICE_JOYPAD && index==0 && id<16 && (keys&(1u<<id)) ? 1:0;
}
static void closeCore(){
    if(loaded){retro_unload_game();loaded=false;}
    if(initialized){retro_deinit();initialized=false;}
    rom.clear();audio.clear();keys=0;
}
extern "C" JNIEXPORT jboolean JNICALL Java_org_rescuerangers_expansion_MainActivity_loadCore(JNIEnv *env,jclass,jbyteArray bytes,jstring directory){
    closeCore();
    if(!bytes||!directory||env->GetArrayLength(bytes)!=262160)return JNI_FALSE;
    const char *path=env->GetStringUTFChars(directory,nullptr);
    if(!path)return JNI_FALSE;
    systemDir=path;env->ReleaseStringUTFChars(directory,path);
    rom.resize(env->GetArrayLength(bytes));
    env->GetByteArrayRegion(bytes,0,rom.size(),reinterpret_cast<jbyte *>(rom.data()));
    if(env->ExceptionCheck()){rom.clear();return JNI_FALSE;}
    std::fill(video.begin(),video.end(),static_cast<jint>(0xff000000));
    retro_set_environment(environment);retro_set_video_refresh(frame);
    retro_set_audio_sample(sample);retro_set_audio_sample_batch(batch);
    retro_set_input_poll(poll);retro_set_input_state(input);
    retro_init();initialized=true;
    retro_game_info info{};info.path="local.nes";info.data=rom.data();info.size=rom.size();
    loaded=retro_load_game(&info);
    if(!loaded){closeCore();return JNI_FALSE;}
    retro_set_controller_port_device(0,RETRO_DEVICE_JOYPAD);
    retro_system_av_info av{};retro_get_system_av_info(&av);
    if(retro_get_region()!=RETRO_REGION_PAL||av.timing.fps<49||av.timing.fps>51||
        av.timing.sample_rate<8000||av.timing.sample_rate>192000||
        av.geometry.base_width!=256||av.geometry.base_height!=240){
        closeCore();return JNI_FALSE;
    }
    sampleRate=av.timing.sample_rate;
    return JNI_TRUE;
}
extern "C" JNIEXPORT jint JNICALL Java_org_rescuerangers_expansion_MainActivity_rate(JNIEnv *,jclass){return static_cast<jint>(sampleRate);}
extern "C" JNIEXPORT jint JNICALL Java_org_rescuerangers_expansion_MainActivity_step(JNIEnv *env,jclass,jint mask,jintArray pixels,jshortArray sound){
    if(!loaded||!pixels||!sound||env->GetArrayLength(pixels)<256*240)return 0;
    keys=static_cast<unsigned>(mask);audio.clear();retro_run();
    env->SetIntArrayRegion(pixels,0,video.size(),video.data());
    const auto n=std::min<size_t>(audio.size(),env->GetArrayLength(sound));
    if(n)env->SetShortArrayRegion(sound,0,n,audio.data());
    return static_cast<jint>(n);
}
extern "C" JNIEXPORT jbyteArray JNICALL Java_org_rescuerangers_expansion_MainActivity_saveCore(JNIEnv *env,jclass){
    if(!loaded)return nullptr;
    size_t n=retro_serialize_size();if(!n||n>4*1024*1024)return nullptr;
    std::vector<uint8_t> state(n);if(!retro_serialize(state.data(),n))return nullptr;
    auto b=env->NewByteArray(n);if(b)env->SetByteArrayRegion(b,0,n,reinterpret_cast<const jbyte *>(state.data()));return b;
}
extern "C" JNIEXPORT jboolean JNICALL Java_org_rescuerangers_expansion_MainActivity_restoreCore(JNIEnv *env,jclass,jbyteArray bytes){
    if(!loaded||!bytes)return JNI_FALSE;
    size_t n=env->GetArrayLength(bytes);if(!n||n>4*1024*1024||n!=retro_serialize_size())return JNI_FALSE;
    std::vector<uint8_t> s(n);env->GetByteArrayRegion(bytes,0,n,reinterpret_cast<jbyte *>(s.data()));
    if(env->ExceptionCheck())return JNI_FALSE;
    keys=0;audio.clear();return retro_unserialize(s.data(),n)?JNI_TRUE:JNI_FALSE;
}
extern "C" JNIEXPORT void JNICALL Java_org_rescuerangers_expansion_MainActivity_close(JNIEnv *,jclass){closeCore();}

// Called solely by MusicSession's sound worker between core frames. The classic
// Activity has its own process and never invokes this entry point.
extern "C" JNIEXPORT jboolean JNICALL Java_org_rescuerangers_expansion_MusicSession_submitEffect(JNIEnv *,jclass,jint cue){
    if(!loaded || !(cue==0x22||cue==0x24||cue==0x25||cue==0x2d||cue==0x32||cue==0x52||cue==0x72))return JNI_FALSE;
    // The verified private reset harness starts at FEF0 and owns the mailbox.
    const size_t reset=16+7*16384+0x3ffc;
    if(rom.size()!=262160||rom[reset]!=0xf0||rom[reset+1]!=0xfe)return JNI_FALSE;
    auto *ram=static_cast<uint8_t *>(retro_get_memory_data(RETRO_MEMORY_SYSTEM_RAM));
    if(!ram||retro_get_memory_size(RETRO_MEMORY_SYSTEM_RAM)!=2048||ram[0x7ff]!=0)return JNI_FALSE;
    ram[0x7ff]=static_cast<uint8_t>(cue);return JNI_TRUE;
}
