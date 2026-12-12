package org.rescuerangers.expansion;
import java.util.ArrayList;
import java.util.Random;
import java.nio.file.Files;
import java.nio.file.Paths;

public final class FrontendTest {
    static void check(boolean value,String message){if(!value)throw new AssertionError(message);}
    static void near(float a,float b){check(Math.abs(a-b)<.01,"geometry "+a+" != "+b);}
    public static void main(String[] args)throws Exception{
        TouchInput touch=new TouchInput();
        int diagonal=TouchInput.direction(-.6f,-.6f),a=1<<8,b=1;
        touch.set(47,diagonal);touch.set(91,a);touch.set(12,b);
        check(touch.mask()==(diagonal|a|b),"three finger diagonal+A+B");
        touch.set(91,a|b);touch.remove(12);check(touch.mask()==(diagonal|a|b),"overlap retained");
        touch.set(47,TouchInput.direction(.8f,0));check(touch.mask()==((1<<7)|a|b),"slide");
        touch.clear();check(touch.mask()==0,"cancel");
        check(TouchInput.direction(0,0)==0&&TouchInput.direction(2,0)==0,"deadzone/outside");
        for(int[] wh:new int[][]{{2400,1080},{3200,1440},{640,480},{200,100},{1080,2400}}){
            float[] full=DisplayGeometry.bounds(wh[0],wh[1],0);near(full[2],wh[0]);near(full[3],wh[1]);
            float[] fit=DisplayGeometry.bounds(wh[0],wh[1],1);near((fit[2]-fit[0])/(fit[3]-fit[1]),4/3f);
            for(int mode=0;mode<3;mode++){
                float[] r=DisplayGeometry.bounds(wh[0],wh[1],mode);
                check(r[0]>=0&&r[1]>=0&&r[2]<=wh[0]+.01&&r[3]<=wh[1]+.01,"bounds");
                if(mode==2&&wh[0]>=256&&wh[1]>=240){float z=(r[2]-r[0])/256;near(z,(float)Math.floor(z));near(r[0],(float)Math.floor(r[0]));}
            }
        }
        long interval=Math.round(1e9/50.00698);
        for(int refresh:new int[]{60,90,120,144}){
            FrameClock clock=new FrameClock();int frames=0;
            for(long tick=0;tick<refresh*600;tick++)frames+=clock.frames(Math.round(tick*1e9/refresh),interval);
            check(Math.abs(frames-600e9/interval)<=2,"PAL cadence at "+refresh+": "+frames);
            check(clock.frames(900_000_000_000L,interval)==1,"stall backlog bounded");
            clock.reset();check(clock.frames(901_000_000_000L,interval)==1,"resume rebase");
        }
        // Force wrap, partial writes and backpressure; verify every sample in order.
        PcmQueue pcm=new PcmQueue(97);ArrayList<Short> expected=new ArrayList<>(),actual=new ArrayList<>();Random random=new Random(7);
        for(int frame=0;frame<1000;frame++){
            short[] samples=new short[32];for(int i=0;i<32;i++)samples[i]=(short)(frame*32+i);
            while(!pcm.offer(samples,32))pcm.drain((data,off,n)->{int k=Math.min(n,random.nextInt(20));for(int i=0;i<k;i++)actual.add(data[off+i]);return k;});
            for(short sample:samples)expected.add(sample);
            pcm.drain((data,off,n)->{int k=Math.min(n,random.nextInt(20));for(int i=0;i<k;i++)actual.add(data[off+i]);return k;});
        }
        pcm.drain((data,off,n)->{for(int i=0;i<n;i++)actual.add(data[off+i]);return n;});
        check(actual.equals(expected),"lossless PCM partial/zero/wrap writes");
        check(pcm.offer(new short[97],97),"full FIFO");check(!pcm.offer(new short[1],1)&&pcm.size()==97,"overflow explicit");
        check(pcm.drain((d,o,n)->-6)==-6&&pcm.size()==97,"error retains queue");pcm.clear();check(pcm.size()==0,"pause flush");
        String classic=StateSlots.name(RomData.SHA),expansion=StateSlots.name(ExperimentalRom.EXPECTED),synthetic=StateSlots.name(RomData.sha(SyntheticRom.create()));
        check(!classic.equals(expansion)&&!classic.equals(synthetic)&&!expansion.equals(synthetic),"state isolation");
        check(!StateSlots.name(new String(new char[64]).replace("\0","a")).equals(StateSlots.name(new String(new char[64]).replace("\0","b"))),"version isolation");
        try{StateSlots.name("../oops");throw new AssertionError("unsafe name");}catch(IllegalArgumentException ok){}
        check(SyntheticRom.create().length==262160,"fixture bridge size");
        if(args.length>0)Files.write(Paths.get(args[0]),SyntheticRom.create());
        System.out.println("PASS: multitouch, display, 10-minute PAL cadence at 60/90/120/144 Hz, PCM FIFO, state isolation");
    }
}
