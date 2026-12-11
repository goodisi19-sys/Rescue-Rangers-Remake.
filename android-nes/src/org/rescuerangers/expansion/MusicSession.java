package org.rescuerangers.expansion;

import android.app.Activity;
import android.content.Context;
import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioTrack;
import java.io.*;
import java.util.concurrent.atomic.AtomicBoolean;

/** Original PAL sound-driver playback, separate from the classic Activity process. */
public final class MusicSession {
    private static final int PAL_STARTUP_FRAMES = 8;
    private static final int VIRTUAL_NES_A = 1 << 8;
    private static Worker worker;
    private static volatile String lastError="";
    private MusicSession() {}
    public static synchronized boolean play(Activity host,int cue) {
        if(host==null || !SoundRom.supported(cue)) return false;
        if(worker!=null && worker.isAlive() && worker.cue==cue && worker.running) return true;
        if(!stop()) return false;
        try {
            Context context=host.getApplicationContext();
            byte[] data;
            File saved=new File(context.getFilesDir(),"original-europe.nes");
            if(saved.isFile()) data=RomData.read(new FileInputStream(saved),RomData.SIZE);
            else data=RomData.read(context.getAssets().open("original-europe.nes"),RomData.SIZE);
            byte[] sound=SoundRom.create(data,cue);
            lastError="";
            worker=new Worker(context.getFilesDir().getAbsolutePath(),sound,cue);
            worker.start();
            return true;
        }catch(Exception e){lastError=e.toString();return false;}
    }
    public static synchronized boolean stop() {
        if(worker==null)return true;
        worker.running=false;
        worker.interrupt();
        try {worker.join(1000);}catch(InterruptedException e){Thread.currentThread().interrupt();}
        if(worker.isAlive())return false;
        worker=null;
        return true;
    }
    public static synchronized boolean isPlaying(){return worker!=null&&worker.isAlive()&&worker.running;}

    /** Queue the verified stock landing effect on the currently playing session. */
    public static synchronized boolean playEffect(String event) {
        if (!"land".equals(event) || !isPlaying()) return false;
        worker.landingPending.set(true);
        return true;
    }
    public static String error(){return lastError;}
    private static final class Worker extends Thread {
        volatile boolean running=true;
        final AtomicBoolean landingPending = new AtomicBoolean();
        final String dir;
        final byte[] image;
        final int cue;
        Worker(String dir,byte[] image,int cue){super("PAL music");this.dir=dir;this.image=image;this.cue=cue;}
        @Override public void run(){
            AudioTrack track=null;
            boolean loaded=false;
            try {
                loaded=MainActivity.loadCore(image,dir);
                if(!loaded)throw new IOException("PAL sound core failed to load");
                int hz=MainActivity.rate();
                int min=AudioTrack.getMinBufferSize(hz,AudioFormat.CHANNEL_OUT_STEREO,AudioFormat.ENCODING_PCM_16BIT);
                if(min<=0)throw new IOException("Unsupported audio sample rate");
                track=new AudioTrack.Builder().setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build())
                    .setAudioFormat(new AudioFormat.Builder().setSampleRate(hz).setEncoding(AudioFormat.ENCODING_PCM_16BIT).setChannelMask(AudioFormat.CHANNEL_OUT_STEREO).build())
                    .setTransferMode(AudioTrack.MODE_STREAM).setBufferSizeInBytes(Math.max(min,hz*4/8)).build();
                if(track.getState()!=AudioTrack.STATE_INITIALIZED)throw new IOException("AudioTrack init failed");
                track.play();
                int[] pixels=new int[256*240];
                short[] pcm=new short[16384];
                long next=System.nanoTime();
                int startupFrames = PAL_STARTUP_FRAMES;
                while(running){
                    int effectInput = 0;
                    if (startupFrames > 0) startupFrames--;
                    else if (landingPending.getAndSet(false)) effectInput = VIRTUAL_NES_A;
                    int count=MainActivity.step(effectInput,0,pixels,pcm);
                    int off=0;
                    while(running&&off<count){
                        int n=track.write(pcm,off,count-off,AudioTrack.WRITE_NON_BLOCKING);
                        if(n<0)throw new IOException("AudioTrack write "+n);
                        if(n==0)Thread.sleep(2);else off+=n;
                    }
                    next+=20_000_000L;
                    long delay=next-System.nanoTime();
                    if(delay>0)Thread.sleep(delay/1_000_000L,(int)(delay%1_000_000L));
                    else if(delay< -100_000_000L)next=System.nanoTime();
                }
            }catch(InterruptedException e){Thread.currentThread().interrupt();}
            catch(Throwable e){lastError=e.toString();}
            finally{
                running=false;
                if(track!=null){try{track.stop();}catch(RuntimeException ignored){}track.release();}
                if(loaded)MainActivity.close();
            }
        }
    }
}
