package org.rescuerangers.expansion;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.Context;
import android.content.Intent;
import android.graphics.*;
import android.hardware.input.InputManager;
import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioTrack;
import android.os.Bundle;
import android.os.Build;
import android.util.AtomicFile;
import android.view.*;
import android.widget.*;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.HashMap;
import android.content.SharedPreferences;

public final class MainActivity extends Activity {
    static { System.loadLibrary("retro"); System.loadLibrary("nesbridge"); }
    private static native boolean loadCore(byte[] rom,String dir);
    private static native int rate();
    private static native double fps();
    private static native int step(int keys,int[] pixels,short[] sound);
    private static native byte[] saveCore();
    private static native boolean restoreCore(byte[] state);
    private static native void close();
    private static final int REQUEST_ROM=10, REQUEST_PATCH=11;
    private final int[] pixels=new int[256*240];
    private final short[] sound=new short[16384];
    private final PhysicalInput physical=new PhysicalInput();
    private final InputManager.InputDeviceListener inputListener=new InputManager.InputDeviceListener(){
        @Override public void onInputDeviceAdded(int id){}
        @Override public void onInputDeviceChanged(int id){}
        @Override public void onInputDeviceRemoved(int id){physical.remove(id);gamepadSeen=false;if(screen!=null)screen.invalidate();}
    };
    private InputManager inputManager;
    private int touch=0;
    private AudioTrack audio;
    private int audioSubmitted=0,audioPrime=0;
    private boolean audioPlaying=false;
    private boolean running=false,loaded=false,resumed=false;
    private final FrameClock clock=new FrameClock();
    private PcmQueue pcm=new PcmQueue(8192);
    private SharedPreferences prefs;
    private int scaleMode=0,touchMode=0;
    private boolean smooth=false,crt=false,muted=false,gamepadSeen=false,editing=false,menuOpen=false,userPaused=false,home=true;
    private int selected=0,editPointer=-1,homeChoice=0,homeAxis=0;
    private final TouchInput touches=new TouchInput();
    private final String[] scaleNames={"На весь экран","Сохранить 4:3","Целочисленный масштаб"};
    private final String[] touchNames={"Авто","Всегда","Скрыть"};
    private long frameIntervalNs=20_000_000L;
    private Screen screen;
    private String status="";
    private long homeOpened=android.os.SystemClock.uptimeMillis();
    private String activeHash=RomData.SHA;
    private boolean privateBundle=false;
    private String campaignLabel(){
        if(activeHash.equals(SyntheticRom.HASH))return "Синтетический PAL · тест оболочки";
        if(activeHash.equals(RomData.SHA))return "Классическая кампания";
        if(activeHash.equals(ExperimentalRom.EXPECTED))return "Экспериментальная карта";
        return "Операция «Золотой ход»";
    }
    private final Choreographer.FrameCallback tick=new Choreographer.FrameCallback(){
        @Override public void doFrame(long t){
            if(!running)return;
            int n=clock.frames(t,frameIntervalNs);
            if(clock.discontinuity){resetAudio();pcm.clear();}
            drainAudio();
            for(int i=0;i<n;i++){
                int count=step(touch|physical.mask(),pixels,sound);
                if(audio!=null&&!muted&&count>0){
                    if(!pcm.offer(sound,count)){
                        // Device stall: explicitly discard stale audio, never accumulate latency.
                        resetAudio();pcm.clear();
                        pcm.offer(sound,count);
                    }
                    drainAudio();
                }
            }
            if(n>0)screen.update();
            Choreographer.getInstance().postFrameCallback(this);
        }
    };
    @Override public void onCreate(Bundle b){
        super.onCreate(b);
        inputManager=(InputManager)getSystemService(Context.INPUT_SERVICE);
        if(inputManager!=null)inputManager.registerInputDeviceListener(inputListener,null);
        immersive();
        prefs=getSharedPreferences("nes_overlay_v2",MODE_PRIVATE);
        scaleMode=Math.max(0,Math.min(2,prefs.getInt("scale",0)));
        touchMode=Math.max(0,Math.min(2,prefs.getInt("touch",0)));
        smooth=prefs.getBoolean("smooth",false);crt=prefs.getBoolean("crt",false);muted=prefs.getBoolean("muted",false);
        if(Build.VERSION.SDK_INT>=28){
            WindowManager.LayoutParams lp=getWindow().getAttributes();
            lp.layoutInDisplayCutoutMode=WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
            getWindow().setAttributes(lp);
        }
        try{privateBundle=getAssets().list("private-game").length>0;}catch(IOException ignored){}
        screen=new Screen();setContentView(screen);
    }

    private AtomicFile romFile(){return new AtomicFile(new File(getFilesDir(),"original-europe.nes"));}
    private AtomicFile stateFile(){
        String name=StateSlots.name(activeHash);
        return new AtomicFile(new File(getFilesDir(),name));
    }
    private void write(AtomicFile f,byte[] data)throws IOException{
        FileOutputStream out=null;
        try{out=f.startWrite();out.write(data);f.finishWrite(out);}
        catch(IOException e){if(out!=null)f.failWrite(out);throw e;}
    }
    private void immersive(){
        getWindow().getDecorView().setSystemUiVisibility(5894);
        if(Build.VERSION.SDK_INT>=30){
            getWindow().setDecorFitsSystemWindows(false);
            WindowInsetsController c=getWindow().getInsetsController();
            if(c!=null){c.hide(WindowInsets.Type.systemBars());c.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);}
        }
    }
    @Override public void onWindowFocusChanged(boolean hasFocus){
        super.onWindowFocusChanged(hasFocus);
        if(hasFocus){immersive();start();}
        else stop();
    }
    private void setStatus(String message){
        status=message;
        if(screen!=null)screen.invalidate();
        if(loaded&&!message.equals(campaignLabel()))Toast.makeText(this,message,Toast.LENGTH_SHORT).show();
    }
    private void persistOptions(){
        prefs.edit().putInt("scale",scaleMode).putInt("touch",touchMode).putBoolean("smooth",smooth).putBoolean("crt",crt).putBoolean("muted",muted).apply();
        screen.invalidate();
    }
    private void openMenu(){
        if(menuOpen||editing)return;
        menuOpen=true;stop();showMenu();
    }
    private void closeMenu(){
        menuOpen=false;immersive();
        if(!userPaused)start();
        screen.invalidate();
    }
    private void showMenu(){
        String[] items={"Продолжить", "Быстрое сохранение","Быстрая загрузка",
            "Экран: "+scaleNames[scaleMode],"Пиксели: "+(smooth?"сглаживание":"чёткие"),
            "CRT: "+(crt?"вкл":"выкл"),"Звук: "+(muted?"выкл":"вкл"),
            "Кнопки: "+touchNames[touchMode],"Раскладка кнопок","Сменить кампанию"};
        new AlertDialog.Builder(this).setTitle(campaignLabel()).setItems(items,(d,i)->{
            switch(i){
                case 0:userPaused=false;closeMenu();return;
                case 1:store();break;
                case 2:restore();break;
                case 3:scaleMode=(scaleMode+1)%3;persistOptions();break;
                case 4:smooth=!smooth;persistOptions();break;
                case 5:crt=!crt;persistOptions();break;
                case 6:muted=!muted;persistOptions();break;
                case 7:touchMode=(touchMode+1)%3;persistOptions();break;
                case 8:menuOpen=false;editing=true;selected=0;screen.invalidate();return;
                case 9:menuOpen=false;home=true;homeOpened=android.os.SystemClock.uptimeMillis();screen.invalidate();return;
            }
            showMenu();
        }).setOnCancelListener(d->closeMenu()).show();
    }
    @Override public void onBackPressed(){
        if(editing){screen.finishEditing();return;}
        if(home){super.onBackPressed();return;}openMenu();
    }
    private int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    private void launchCampaign(int which){
        try{
            if(which==2){openVerified(SyntheticRom.create(),SyntheticRom.HASH);return;}
            if(which==0){if(!privateBundle&&!romFile().getBaseFile().isFile())pick(REQUEST_ROM);else open(original());return;}
            if(!privateBundle){if(!romFile().getBaseFile().isFile()){setStatus("Сначала импортируйте оригинальную игру, затем IPS дополнения");return;}pick(REQUEST_PATCH);return;}
            byte[] data=RomData.read(getAssets().open("private-game/expansion.nes"),RomData.EXPANSION_SIZE);
            byte[] hash=RomData.read(getAssets().open("private-game/expansion.sha256"),64);
            RomData.validateExpansion(data,new String(hash,StandardCharsets.US_ASCII));openVerified(data,RomData.sha(data));
        }catch(Exception e){showError(e);}
    }
    private byte[] original()throws Exception{
        InputStream input=privateBundle?getAssets().open("private-game/original.nes"):romFile().openRead();
        byte[] data=RomData.read(input,RomData.SIZE);
        RomData.validate(data);return data;
    }
    private void pick(int request){
        stop();
        Intent i=new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("*/*");
        startActivityForResult(i,request);
    }
    @Override protected void onActivityResult(int request,int result,Intent data){
        super.onActivityResult(request,result,data);
        if(request!=REQUEST_ROM&&request!=REQUEST_PATCH)return;
        if(result!=RESULT_OK||data==null||data.getData()==null){if(loaded&&resumed)start();return;}
        try{
            if(request==REQUEST_PATCH){
                byte[] patch=RomData.read(getContentResolver().openInputStream(data.getData()),ExperimentalRom.PATCH_LIMIT);
                byte[] modified=ExperimentalRom.apply(original(),patch);
                open(modified);
            }else{
                byte[] rom=RomData.read(getContentResolver().openInputStream(data.getData()),RomData.SIZE);
                RomData.validate(rom);
                open(rom);
                write(romFile(),rom);
            }
        }catch(Exception e){showError(e);if(loaded&&resumed)start();}
    }
    private void open(byte[] data)throws Exception{
        String nextHash=RomData.sha(data);
        if(!nextHash.equals(RomData.SHA)&&!nextHash.equals(ExperimentalRom.EXPECTED))throw new IOException("Неизвестная версия ROM");
        openVerified(data,nextHash);
    }
    private void openVerified(byte[] data,String nextHash)throws Exception{
        if(loaded&&activeHash.equals(nextHash)){
            home=false;userPaused=false;menuOpen=false;screen.invalidate();start();return;
        }
        stop();releaseAudio();loaded=false;
        if(!loadCore(data,getFilesDir().getAbsolutePath()))throw new IOException("Ядро не смогло открыть ROM в режиме PAL");
        double coreFps=fps();
        if((Double.isNaN(coreFps)||Double.isInfinite(coreFps))||coreFps<45||coreFps>55)throw new IOException("Ожидалось PAL-ядро 50 Гц");
        frameIntervalNs=Math.round(1_000_000_000d/coreFps);
        activeHash=nextHash;loaded=true;setStatus(campaignLabel());
        int hz=rate();
        audioPrime=(int)Math.floor(hz*2d/coreFps)*2;
        int min=AudioTrack.getMinBufferSize(hz,AudioFormat.CHANNEL_OUT_STEREO,AudioFormat.ENCODING_PCM_16BIT);
        if(min>0){
            try{
                audio=new AudioTrack.Builder().setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build())
                    .setAudioFormat(new AudioFormat.Builder().setSampleRate(hz).setEncoding(AudioFormat.ENCODING_PCM_16BIT).setChannelMask(AudioFormat.CHANNEL_OUT_STEREO).build())
                    .setTransferMode(AudioTrack.MODE_STREAM).setBufferSizeInBytes(Math.max(min,hz*4/25)).build();
                if(audio.getState()!=AudioTrack.STATE_INITIALIZED)releaseAudio();
            }catch(RuntimeException e){releaseAudio();}
        }
        if(audio==null)setStatus(campaignLabel()+" • без звука");
        home=false;userPaused=false;menuOpen=false;screen.invalidate();
        pcm=new PcmQueue(Math.max(4096,hz*2/12));
        if(resumed)start();
    }
    private void drainAudio(){
        if(audio==null||muted)return;
        int result=pcm.drain((data,offset,count)->{
            int written=audio.write(data,offset,count,AudioTrack.WRITE_NON_BLOCKING);
            if(written>0){if(!audioPlaying)audioSubmitted+=written;if(!audioPlaying&&audioSubmitted>=audioPrime){audio.play();audioPlaying=true;}}
            return written;
        });
        if(result<0){releaseAudio();pcm.clear();setStatus("Аудиоустройство недоступно");}
    }
    private void resetAudio(){
        audioSubmitted=0;audioPlaying=false;
        if(audio!=null){audio.pause();audio.flush();}
    }
    private void releaseAudio(){if(audio!=null){audio.release();audio=null;}audioSubmitted=0;audioPlaying=false;}
    private void clearInputs(){touch=0;physical.clear();touches.clear();if(screen!=null)screen.invalidate();}
    private void start(){
        if(!loaded||running||!resumed||userPaused||menuOpen||editing||home)return;
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        running=true;clock.reset();pcm.clear();
        audioSubmitted=0;audioPlaying=false;
        Choreographer.getInstance().postFrameCallback(tick);
    }
    private void stop(){
        running=false;getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        Choreographer.getInstance().removeFrameCallback(tick);
        clearInputs();clock.reset();pcm.clear();
        resetAudio();
    }
    private void store(){
        if(!loaded)return;
        try{byte[] s=saveCore();if(s==null)throw new IOException("Сохранение недоступно");write(stateFile(),s);setStatus("Сохранено");}
        catch(Exception e){showError(e);}
    }
    private void restore(){
        if(!loaded)return;
        try{
            byte[] s=RomData.read(stateFile().openRead(),4*1024*1024);
            clearInputs();
            if(!restoreCore(s))throw new IOException("Несовместимое сохранение");
            clock.reset();pcm.clear();resetAudio();
            setStatus("Сохранение загружено");
        }catch(Exception e){showError(e);}
    }
    private void showError(Exception e){setStatus(e.getMessage()==null?"Ошибка":e.getMessage());}
    @Override protected void onResume(){super.onResume();resumed=true;start();}
    @Override protected void onPause(){resumed=false;stop();super.onPause();}
    @Override protected void onDestroy(){
        if(inputManager!=null)inputManager.unregisterInputDeviceListener(inputListener);
        stop();releaseAudio();close();loaded=false;super.onDestroy();
    }
    private int keyBit(int k){
        switch(k){
            case KeyEvent.KEYCODE_DPAD_LEFT:case KeyEvent.KEYCODE_A:return 6;
            case KeyEvent.KEYCODE_DPAD_RIGHT:case KeyEvent.KEYCODE_D:return 7;
            case KeyEvent.KEYCODE_DPAD_UP:case KeyEvent.KEYCODE_W:return 4;
            case KeyEvent.KEYCODE_DPAD_DOWN:case KeyEvent.KEYCODE_S:return 5;
            case KeyEvent.KEYCODE_BUTTON_A:case KeyEvent.KEYCODE_X:return 8;
            case KeyEvent.KEYCODE_BUTTON_B:case KeyEvent.KEYCODE_Z:return 0;
            case KeyEvent.KEYCODE_BUTTON_START:case KeyEvent.KEYCODE_ENTER:return 3;
            case KeyEvent.KEYCODE_BUTTON_SELECT:case KeyEvent.KEYCODE_SHIFT_LEFT:return 2;
            default:return -1;
        }
    }
    @Override public boolean dispatchKeyEvent(KeyEvent e){
        if(home){
            int code=e.getKeyCode();
            if(code==KeyEvent.KEYCODE_DPAD_DOWN||code==KeyEvent.KEYCODE_DPAD_UP||code==KeyEvent.KEYCODE_BUTTON_A||code==KeyEvent.KEYCODE_ENTER||code==KeyEvent.KEYCODE_BUTTON_START){
                if(e.getAction()==KeyEvent.ACTION_DOWN&&e.getRepeatCount()==0){
                    if(code==KeyEvent.KEYCODE_DPAD_DOWN)homeChoice=(homeChoice+1)%3;
                    else if(code==KeyEvent.KEYCODE_DPAD_UP)homeChoice=(homeChoice+2)%3;
                    else launchCampaign(homeChoice);
                    screen.invalidate();
                }return true;
            }
        }
        if(menuOpen||editing)return super.dispatchKeyEvent(e);
        int bit=keyBit(e.getKeyCode());
        if(bit<0||!loaded)return super.dispatchKeyEvent(e);
        int key=e.getKeyCode();
        if(e.getAction()==KeyEvent.ACTION_DOWN&&running){
            if((e.getSource()&InputDevice.SOURCE_GAMEPAD)==InputDevice.SOURCE_GAMEPAD){gamepadSeen=true;touch=0;touches.clear();screen.invalidate();}
            physical.press(e.getDeviceId(),key,1<<bit);
        }
        else if(e.getAction()==KeyEvent.ACTION_UP)physical.release(e.getDeviceId(),key);
        return true;
    }
    @Override public boolean onGenericMotionEvent(MotionEvent e){
        if(home&&(e.getSource()&InputDevice.SOURCE_JOYSTICK)==InputDevice.SOURCE_JOYSTICK){
            float y=e.getAxisValue(MotionEvent.AXIS_HAT_Y);if(Math.abs(y)<.5f)y=e.getAxisValue(MotionEvent.AXIS_Y);
            int direction=y<-.5f?-1:y>.5f?1:0;
            if(direction!=0&&homeAxis==0){homeChoice=(homeChoice+direction+3)%3;screen.invalidate();}
            homeAxis=direction;return true;
        }
        if((e.getSource()&InputDevice.SOURCE_JOYSTICK)==InputDevice.SOURCE_JOYSTICK&&e.getAction()==MotionEvent.ACTION_MOVE&&running){
            gamepadSeen=true;touch=0;touches.clear();screen.invalidate();
            float x=e.getAxisValue(MotionEvent.AXIS_X),y=e.getAxisValue(MotionEvent.AXIS_Y);
            float hx=e.getAxisValue(MotionEvent.AXIS_HAT_X),hy=e.getAxisValue(MotionEvent.AXIS_HAT_Y);
            if(Math.abs(hx)>.5f)x=hx;if(Math.abs(hy)>.5f)y=hy;
            physical.axes(e.getDeviceId(),(x<-.5f?1<<6:x>.5f?1<<7:0)|(y<-.5f?1<<4:y>.5f?1<<5:0));return true;
        }
        return super.onGenericMotionEvent(e);
    }
    private final class Screen extends View{
        final Bitmap bitmap=Bitmap.createBitmap(256,240,Bitmap.Config.ARGB_8888);
        final Paint imagePaint=new Paint(),ui=new Paint(Paint.ANTI_ALIAS_FLAG);
        final RectF rect=new RectF();
        final float[] bounds=new float[4];
        // D-pad, B, A, SELECT, START, pause, menu.
        final String[] labels={"D-PAD","B","A","SELECT","START","Ⅱ","☰"};
        final float[] dx={.13f,.80f,.91f,.42f,.57f,.87f,.95f};
        final float[] dy={.75f,.81f,.68f,.89f,.89f,.10f,.10f};
        final float[] dr={.22f,.13f,.13f,.075f,.075f,.07f,.07f};
        final float[] x=dx.clone(),y=dy.clone(),radius=dr.clone(),opacity=new float[7];
        Screen(){
            super(MainActivity.this);setFocusable(true);setFocusableInTouchMode(true);
            Arrays.fill(opacity,.42f);opacity[5]=opacity[6]=.65f;
            for(int i=0;i<7;i++){
                x[i]=clamp(prefs.getFloat("x"+i,dx[i]),.02f,.98f);
                y[i]=clamp(prefs.getFloat("y"+i,dy[i]),.02f,.98f);
                radius[i]=clamp(prefs.getFloat("r"+i,dr[i]),.04f,.30f);
                opacity[i]=clamp(prefs.getFloat("a"+i,opacity[i]),.15f,1f);
            }
        }
        float clamp(float v,float lo,float hi){return Math.max(lo,Math.min(hi,v));}
        float unit(){return Math.min(getWidth(),getHeight());}
        float rad(int i){return Math.max(dp(15),radius[i]*unit());}
        float cx(int i){float r=rad(i);return clamp(x[i]*getWidth(),r+dp(4),getWidth()-r-dp(4));}
        float cy(int i){float r=rad(i);return clamp(y[i]*getHeight(),r+dp(4),getHeight()-r-dp(4));}
        boolean controlsVisible(){return editing||touchMode==1||(touchMode==0&&!gamepadSeen);}
        void update(){bitmap.setPixels(pixels,0,256,0,0,256,240);invalidate();}
        void saveLayout(){
            SharedPreferences.Editor e=prefs.edit();
            for(int i=0;i<7;i++)e.putFloat("x"+i,x[i]).putFloat("y"+i,y[i]).putFloat("r"+i,radius[i]).putFloat("a"+i,opacity[i]);
            e.apply();
        }
        void finishEditing(){editing=false;editPointer=-1;saveLayout();clearInputs();menuOpen=true;showMenu();}
        void resetLayout(){
            System.arraycopy(dx,0,x,0,7);System.arraycopy(dy,0,y,0,7);System.arraycopy(dr,0,radius,0,7);
            Arrays.fill(opacity,.42f);opacity[5]=opacity[6]=.65f;saveLayout();
        }
        void color(int c,int alpha){ui.setColor(c);ui.setAlpha(alpha);ui.setStyle(Paint.Style.FILL);}
        void text(Canvas c,String label,float xx,float yy,float size,int alpha){
            color(Color.WHITE,alpha);ui.setTextSize(size);ui.setTextAlign(Paint.Align.CENTER);ui.setTypeface(Typeface.DEFAULT_BOLD);
            c.drawText(label,xx,yy-(ui.ascent()+ui.descent())/2,ui);
        }
        void round(Canvas c,float xx,float yy,float rx,float ry,int col,int alpha){
            color(col,alpha);c.drawRoundRect(new RectF(xx-rx,yy-ry,xx+rx,yy+ry),ry*.65f,ry*.65f,ui);
        }
        void control(Canvas c,int i){
            float xx=cx(i),yy=cy(i),rr=rad(i);int alpha=(int)(255*opacity[i]);
            if(i==0){
                float a=rr*.32f;
                color(0xff181820,alpha);
                c.drawRoundRect(new RectF(xx-a,yy-rr,xx+a,yy+rr),a*.30f,a*.30f,ui);
                c.drawRoundRect(new RectF(xx-rr,yy-a,xx+rr,yy+a),a*.30f,a*.30f,ui);
                int[] bits={4,5,6,7};String[] arrows={"▲","▼","◀","▶"};
                float[] xs={xx,xx,xx-rr*.66f,xx+rr*.66f};
                float[] ys={yy-rr*.66f,yy+rr*.66f,yy,yy};
                for(int k=0;k<4;k++){
                    if((touch&(1<<bits[k]))!=0){color(0xffe6c77e,alpha);c.drawCircle(xs[k],ys[k],a*.9f,ui);}
                    text(c,arrows[k],xs[k],ys[k],a*1.1f,Math.min(255,alpha+55));
                }
                color(0xffd0d0d7,alpha);c.drawCircle(xx,yy,a*.55f,ui);
            }else{
                int bit=i==1?0:i==2?8:i==3?2:i==4?3:-1;
                boolean pressed=bit>=0&&(touch&(1<<bit))!=0;
                int fill=pressed?0xffd19a48:i<=2?0xff702e3a:0xff20212a;
                if(i==3||i==4){
                    round(c,xx,yy,rr*1.18f,rr*.55f,fill,alpha);
                }else{color(fill,alpha);c.drawCircle(xx,yy,rr,ui);}
                text(c,labels[i],xx,yy,rr*(i==3||i==4?.43f:.82f),Math.min(255,alpha+65));
            }
            if(editing&&selected==i){
                ui.setStyle(Paint.Style.STROKE);ui.setStrokeWidth(dp(2));ui.setColor(0xffffd570);ui.setAlpha(255);
                c.drawCircle(xx,yy,rr+dp(3),ui);ui.setStyle(Paint.Style.FILL);
            }
        }
        @Override protected void onDraw(Canvas c){
            super.onDraw(c);c.drawColor(Color.BLACK);
            float width=getWidth(),height=getHeight();
            DisplayGeometry.bounds(getWidth(),getHeight(),scaleMode,bounds);
            rect.set(bounds[0],bounds[1],bounds[2],bounds[3]);
            imagePaint.setFilterBitmap(smooth);
            c.drawBitmap(bitmap,null,rect,imagePaint);
            if(crt&&rect.height()>=480){
                color(Color.BLACK,55);
                float row=rect.height()/240f;
                for(int line=0;line<240;line++)c.drawRect(rect.left,rect.top+(line+.7f)*row,rect.right,rect.top+(line+1)*row,ui);
            }
            if(home){drawHome(c);return;}
            if(activeHash.equals(SyntheticRom.HASH)){
                round(c,width*.5f,dp(16),dp(170),dp(14),0xff101f2a,220);
                text(c,String.format(java.util.Locale.US,"PAL %.5f Hz · input %03X · PCM %d",1e9/frameIntervalNs,touch|physical.mask(),pcm.size()),width*.5f,dp(16),dp(12),255);
            }
            if(controlsVisible())for(int i=0;i<5;i++)control(c,i);
            control(c,5);control(c,6);
            if(userPaused&&!editing){round(c,width*.5f,height*.5f,dp(62),dp(23),0xff171721,200);text(c,"ПАУЗА",width*.5f,height*.5f,dp(16),255);}
            if(editing){
                String[] tools={"Размер −","Размер +","Прозр. −","Прозр. +","Сброс","Готово"};
                float bw=width/6f, bh=dp(40);
                for(int i=0;i<6;i++){round(c,bw*(i+.5f),bh*.5f,bw*.48f,bh*.45f,0xff252532,235);text(c,tools[i],bw*(i+.5f),bh*.5f,Math.min(dp(13),bw*.16f),255);}
                text(c,"Перетащите кнопку • "+labels[selected],width*.5f,dp(57),dp(13),255);
            }
        }
        void drawHome(Canvas c){
            float w=getWidth(),h=getHeight();
            float progress=Math.min(1f,(android.os.SystemClock.uptimeMillis()-homeOpened)/260f);
            c.save();c.translate(0,(1-progress)*dp(12));
            color(0xff101f2a,255);c.drawRect(0,0,w,h,ui);
            color(0xff193440,255);c.drawCircle(w*.13f,h*.1f,h*.65f,ui);
            color(0xffe6bd70,255);c.drawCircle(w*.12f,h*.28f,dp(25),ui);
            text(c,"RR",w*.12f,h*.28f,dp(22),255);
            text(c,"CHIP ’N DALE",w*.5f,h*.15f,dp(15),220);
            text(c,"RESCUE RANGERS 2",w*.5f,h*.26f,Math.min(dp(30),w*.045f),255);
            text(c,"ОПЕРАЦИЯ «ЗОЛОТОЙ ХОД»",w*.5f,h*.35f,dp(13),200);
            String[] cards={"Оригинальная игра", "Операция «Золотой ход» · 12 уровней", "Тест оболочки · синтетический PAL"};
            for(int i=0;i<3;i++){
                float yy=h*(.475f+i*.15f);
                round(c,w*.5f,yy,w*.34f,h*.063f,i==homeChoice?0xff8a5633:0xff254552,255);
                text(c,cards[i],w*.5f,yy,dp(15),255);
            }
            text(c,status.isEmpty()?"Локальные картриджи • Nestopia • PAL":status,w*.5f,h*.94f,dp(12),190);
            c.restore();if(progress<1)postInvalidateOnAnimation();
        }
        int nearest(float px,float py,int from,int to){
            int best=-1;float distance=Float.MAX_VALUE;
            for(int i=from;i<to;i++){
                float dd=(float)Math.hypot(px-cx(i),py-cy(i))/rad(i);
                if(dd<=1.12f&&dd<distance){distance=dd;best=i;}
            }
            return best;
        }
        int padBits(float px,float py){
            float xx=(px-cx(0))/rad(0),yy=(py-cy(0))/rad(0);
            return TouchInput.direction(xx,yy);
        }
        int gameBits(float px,float py){
            if(!controlsVisible()||!running)return 0;
            int bits=padBits(px,py);
            if(bits!=0)return bits;
            for(int i=1;i<=2;i++)if(Math.hypot(px-cx(i),py-cy(i))<=rad(i)*1.12f)bits|=1<<(i==1?0:8);
            if(bits!=0)return bits;
            for(int i=3;i<=4;i++)if(Math.abs(px-cx(i))<=rad(i)*1.3f&&Math.abs(py-cy(i))<=rad(i)*.75f)bits|=1<<(i==3?2:3);
            return bits;
        }
        void updateTouches(MotionEvent e,int omit){
            touches.clear();touch=0;
            for(int i=0;i<e.getPointerCount();i++){
                if(i==omit)continue;
                int bits=gameBits(e.getX(i),e.getY(i));touches.set(e.getPointerId(i),bits);touch=touches.mask();
            }
            invalidate();
        }
        @Override public boolean onTouchEvent(MotionEvent e){
            int action=e.getActionMasked(),idx=e.getActionIndex();
            if(home){
                if(action==MotionEvent.ACTION_UP){
                    float yy=e.getY();float h=getHeight();
                    if(yy>h*.40f&&yy<h*.55f)launchCampaign(0);
                    else if(yy>=h*.55f&&yy<h*.70f)launchCampaign(1);
                    else if(yy>=h*.70f&&yy<h*.85f)launchCampaign(2);
                }return true;
            }
            if(action==MotionEvent.ACTION_CANCEL){editPointer=-1;clearInputs();return true;}
            if(action==MotionEvent.ACTION_DOWN||action==MotionEvent.ACTION_POINTER_DOWN){
                float px=e.getX(idx),py=e.getY(idx);
                if(editing){
                    if(py<dp(40)){
                        int i=Math.min(5,(int)(px*6/getWidth()));
                        switch(i){
                            case 0:radius[selected]=clamp(radius[selected]-.015f,.04f,.30f);break;
                            case 1:radius[selected]=clamp(radius[selected]+.015f,.04f,.30f);break;
                            case 2:opacity[selected]=clamp(opacity[selected]-.10f,.15f,1f);break;
                            case 3:opacity[selected]=clamp(opacity[selected]+.10f,.15f,1f);break;
                            case 4:resetLayout();break;
                            case 5:finishEditing();return true;
                        }
                        saveLayout();invalidate();return true;
                    }
                    int i=nearest(px,py,0,7);
                    if(i>=0){selected=i;editPointer=e.getPointerId(idx);}
                    invalidate();return true;
                }
                int utility=nearest(px,py,5,7);
                if(utility==6){openMenu();return true;}
                if(utility==5){userPaused=!userPaused;if(userPaused)stop();else start();invalidate();return true;}
                gamepadSeen=false;
                updateTouches(e,-1);return true;
            }
            if(action==MotionEvent.ACTION_MOVE){
                if(editing&&editPointer>=0){
                    int i=e.findPointerIndex(editPointer);
                    if(i>=0){float rr=rad(selected);x[selected]=clamp(e.getX(i),rr+dp(4),getWidth()-rr-dp(4))/getWidth();y[selected]=clamp(e.getY(i),rr+dp(4),getHeight()-rr-dp(4))/getHeight();invalidate();}
                }else if(!editing)updateTouches(e,-1);
                return true;
            }
            if(action==MotionEvent.ACTION_UP||action==MotionEvent.ACTION_POINTER_UP){
                if(editing){if(e.getPointerId(idx)==editPointer){editPointer=-1;saveLayout();}invalidate();}
                else updateTouches(e,idx);
                return true;
            }
            return true;
        }
    }
}
