package org.rescuerangers.expansion;

import android.app.Activity;
import android.content.Intent;
import android.graphics.*;
import android.media.AudioAttributes;
import android.media.AudioFormat;
import android.media.AudioTrack;
import android.os.Bundle;
import android.os.Build;
import android.util.AtomicFile;
import android.view.*;
import android.widget.*;
import java.io.*;
import java.util.HashMap;
import java.util.Arrays;
import android.content.SharedPreferences;
import android.app.AlertDialog;

public final class MainActivity extends Activity {
    static { System.loadLibrary("retro"); System.loadLibrary("nesbridge"); }
    static native boolean loadCore(byte[] rom,String dir);
    static native int rate();
    static native int step(int keys,int[] pixels,short[] sound);
    private static native byte[] saveCore();
    private static native boolean restoreCore(byte[] state);
    static native void close();
    private static final int REQUEST_ROM=10, REQUEST_PATCH=11;
    private static final long FRAME_NS=20_000_000L;
    private final int[] pixels=new int[256*240];
    private final short[] sound=new short[16384];
    private final HashMap<Integer,Integer> physical=new HashMap<>();
    private int touch=0,axes=0;
    private AudioTrack audio;
    private boolean running=false,loaded=false,resumed=false;
    private long nextFrame=0;
    private Screen screen;
    private String status="";
    private SharedPreferences prefs;
    private int scaleMode=0, touchMode=0;
    private boolean smooth=false, gamepadSeen=false, editing=false, menuOpen=false, userPaused=false;
    private int selected=0, editPointer=-1;
    private final HashMap<Integer,Integer> touches=new HashMap<>();
    // Small ring preserves unwritten PCM instead of dropping the rest of a frame.
    private final short[] pcmQueue=new short[32768];
    private int pcmHead=0,pcmCount=0,primedFrames=0;
    private boolean audioPlaying=false;
    private final String[] scaleNames={"На весь экран","Сохранить 4:3","Целочисленный масштаб"};
    private final String[] touchNames={"Авто","Всегда","Скрыть"};
    private String activeHash=RomData.SHA;
    private String campaignLabel(){return activeHash.equals(RomData.SHA)?"Классическая кампания":"Экспериментальная карта";}
    private final Choreographer.FrameCallback tick=new Choreographer.FrameCallback(){
        @Override public void doFrame(long t){
            if(!running)return;
            if(nextFrame==0||t-nextFrame>8*FRAME_NS)nextFrame=t;
            drainAudio();
            int n=0;
            while(t>=nextFrame&&n<4){
                n++;
                int keys=touch|axes;
                for(int v:physical.values())keys|=v;
                int count=step(keys,pixels,sound);
                enqueueAudio(count);
                drainAudio();
                if(audio!=null&&!audioPlaying&&++primedFrames>=3){audio.play();audioPlaying=true;}
                nextFrame+=FRAME_NS;
            }
            if(n>0)screen.update();
            Choreographer.getInstance().postFrameCallback(this);
        }
    };
    @Override public void onCreate(Bundle b){
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        immersive();
        prefs=getSharedPreferences("nes_overlay_v2",MODE_PRIVATE);
        scaleMode=Math.max(0,Math.min(2,prefs.getInt("scale",0)));
        touchMode=Math.max(0,Math.min(2,prefs.getInt("touch",0)));
        smooth=prefs.getBoolean("smooth",false);
        if(Build.VERSION.SDK_INT>=28){
            WindowManager.LayoutParams lp=getWindow().getAttributes();
            lp.layoutInDisplayCutoutMode=WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
            getWindow().setAttributes(lp);
        }
        screen=new Screen();
        setContentView(screen);
        File f=romFile().getBaseFile();
        if(f.isFile()){
            try{byte[] data=RomData.read(romFile().openRead(),RomData.SIZE);RomData.validate(data);open(data);}
            catch(Exception e){showError(e);}
        }else{
            // A private personal build can contain the exact validated original ROM.
            // If absent, the user's own cartridge file is imported once.
            try{
                byte[] data=RomData.read(getAssets().open("original-europe.nes"),RomData.SIZE);
                RomData.validate(data);
                write(romFile(),data);
                open(data);
            }catch(FileNotFoundException e){setStatus("Первый запуск: выберите оригинальный PAL ROM");}
            catch(Exception e){showError(e);}
        }
    }
    private AtomicFile romFile(){return new AtomicFile(new File(getFilesDir(),"original-europe.nes"));}
    private AtomicFile stateFile(){return new AtomicFile(new File(getFilesDir(),ExperimentalRom.saveName(activeHash)));}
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
    private void setStatus(String message){
        status=message;
        if(screen!=null)screen.invalidate();
        if(loaded&&!message.equals(campaignLabel()))Toast.makeText(this,message,Toast.LENGTH_SHORT).show();
    }
    private void persistOptions(){
        prefs.edit().putInt("scale",scaleMode).putInt("touch",touchMode).putBoolean("smooth",smooth).apply();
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
        String[] items={userPaused?"Продолжить игру":"Продолжить", "Быстрое сохранение","Быстрая загрузка",
            "Размер экрана: "+scaleNames[scaleMode],"Фильтр: "+(smooth?"Сглаживание":"Чёткие пиксели"),
            "Сенсорные кнопки: "+touchNames[touchMode],"Редактировать управление","Пауза","Выбрать ROM","Выйти в главное меню"};
        new AlertDialog.Builder(this).setTitle("NES").setItems(items,(dialog,i)->{
            switch(i){
                case 0:userPaused=false;closeMenu();break;
                case 1:store();showMenu();break;
                case 2:restore();userPaused=false;closeMenu();break;
                case 3:scaleMode=(scaleMode+1)%3;persistOptions();showMenu();break;
                case 4:smooth=!smooth;persistOptions();showMenu();break;
                case 5:touchMode=(touchMode+1)%3;persistOptions();showMenu();break;
                case 6:menuOpen=false;editing=true;selected=0;screen.invalidate();immersive();break;
                case 7:userPaused=true;closeMenu();break;
                case 8:menuOpen=false;pick(REQUEST_ROM);break;
                case 9:menuOpen=false;finish();break;
            }
        }).setOnCancelListener(d->closeMenu()).show();
    }
    @Override public void onBackPressed(){
        if(editing){screen.finishEditing();return;}
        openMenu();
    }
    @Override public void onWindowFocusChanged(boolean hasFocus){
        super.onWindowFocusChanged(hasFocus);
        if(hasFocus)immersive();
        else clearInputs();
    }
    private int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    private byte[] original()throws Exception{
        byte[] data=RomData.read(romFile().openRead(),RomData.SIZE);
        RomData.validate(data);return data;
    }
    private void chooseMode(){
        new android.app.AlertDialog.Builder(this).setTitle("Режим игры").setItems(new String[]{"Классическая кампания","Проверенная экспериментальная карта (IPS)"},(d,which)->{
            if(which==1){pick(REQUEST_PATCH);return;}
            try{open(original());}catch(Exception e){showError(e);}
        }).show();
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
        stop();releaseAudio();loaded=false;
        if(!loadCore(data,getFilesDir().getAbsolutePath()))throw new IOException("Ядро не смогло открыть ROM в режиме PAL");
        activeHash=nextHash;loaded=true;setStatus(campaignLabel());
        int hz=rate();
        int min=AudioTrack.getMinBufferSize(hz,AudioFormat.CHANNEL_OUT_STEREO,AudioFormat.ENCODING_PCM_16BIT);
        if(min>0){
            try{
                audio=new AudioTrack.Builder().setAudioAttributes(new AudioAttributes.Builder().setUsage(AudioAttributes.USAGE_GAME).setContentType(AudioAttributes.CONTENT_TYPE_MUSIC).build())
                    .setAudioFormat(new AudioFormat.Builder().setSampleRate(hz).setEncoding(AudioFormat.ENCODING_PCM_16BIT).setChannelMask(AudioFormat.CHANNEL_OUT_STEREO).build())
                    .setTransferMode(AudioTrack.MODE_STREAM).setBufferSizeInBytes(Math.max(min,hz*4/10)).build();
                if(audio.getState()!=AudioTrack.STATE_INITIALIZED)releaseAudio();
            }catch(RuntimeException e){releaseAudio();}
        }
        if(audio==null)setStatus(campaignLabel()+" • без звука");
        userPaused=false;
        if(resumed)start();
    }
    private void releaseAudio(){if(audio!=null){audio.release();audio=null;}pcmHead=pcmCount=0;audioPlaying=false;}
    private void enqueueAudio(int count){
        if(audio==null||count<=0)return;
        count=Math.min(count,sound.length)&~1;
        if(pcmCount+count>pcmQueue.length){
            // Exceptional device stall: re-prime rather than accumulating seconds of latency.
            audio.pause();audio.flush();pcmHead=pcmCount=primedFrames=0;audioPlaying=false;
        }
        int tail=(pcmHead+pcmCount)%pcmQueue.length;
        int n=Math.min(count,pcmQueue.length-tail);
        System.arraycopy(sound,0,pcmQueue,tail,n);
        if(n<count)System.arraycopy(sound,n,pcmQueue,0,count-n);
        pcmCount+=count;
    }
    private void drainAudio(){
        if(audio==null)return;
        while(pcmCount>0){
            int n=Math.min(pcmCount,pcmQueue.length-pcmHead);
            int written=audio.write(pcmQueue,pcmHead,n,AudioTrack.WRITE_NON_BLOCKING);
            if(written<=0)break;
            pcmHead=(pcmHead+written)%pcmQueue.length;pcmCount-=written;
        }
    }
    private void clearInputs(){touch=axes=0;physical.clear();touches.clear();if(screen!=null)screen.invalidate();}
    private void start(){
        if(!loaded||running||!resumed||userPaused||menuOpen||editing)return;
        running=true;nextFrame=0;pcmHead=pcmCount=primedFrames=0;audioPlaying=false;
        Choreographer.getInstance().postFrameCallback(tick);
    }
    private void stop(){
        running=false;Choreographer.getInstance().removeFrameCallback(tick);
        clearInputs();nextFrame=0;pcmHead=pcmCount=primedFrames=0;audioPlaying=false;
        if(audio!=null){audio.pause();audio.flush();}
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
            if(audio!=null){audio.pause();audio.flush();}
            pcmHead=pcmCount=primedFrames=0;audioPlaying=false;
            setStatus("Сохранение загружено");
        }catch(Exception e){showError(e);}
    }
    private void showError(Exception e){setStatus(e.getMessage()==null?"Ошибка":e.getMessage());}
    @Override protected void onResume(){super.onResume();resumed=true;start();}
    @Override protected void onPause(){resumed=false;stop();super.onPause();}
    @Override protected void onDestroy(){stop();releaseAudio();close();loaded=false;super.onDestroy();}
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
        int bit=keyBit(e.getKeyCode());
        if(bit<0||!loaded)return super.dispatchKeyEvent(e);
        int key=e.getKeyCode();
        if(e.getAction()==KeyEvent.ACTION_DOWN&&running){
            if((e.getSource()&InputDevice.SOURCE_GAMEPAD)==InputDevice.SOURCE_GAMEPAD){gamepadSeen=true;screen.invalidate();}
            physical.put(key,1<<bit);
        }
        else if(e.getAction()==KeyEvent.ACTION_UP)physical.remove(key);
        return true;
    }
    @Override public boolean onGenericMotionEvent(MotionEvent e){
        if((e.getSource()&InputDevice.SOURCE_JOYSTICK)==InputDevice.SOURCE_JOYSTICK&&e.getAction()==MotionEvent.ACTION_MOVE&&running){
            gamepadSeen=true;screen.invalidate();
            float x=e.getAxisValue(MotionEvent.AXIS_X),y=e.getAxisValue(MotionEvent.AXIS_Y);
            float hx=e.getAxisValue(MotionEvent.AXIS_HAT_X),hy=e.getAxisValue(MotionEvent.AXIS_HAT_Y);
            if(Math.abs(hx)>.5f)x=hx;if(Math.abs(hy)>.5f)y=hy;
            axes=(x<-.5f?1<<6:x>.5f?1<<7:0)|(y<-.5f?1<<4:y>.5f?1<<5:0);return true;
        }
        return super.onGenericMotionEvent(e);
    }
    private final class Screen extends View{
        final Bitmap bitmap=Bitmap.createBitmap(256,240,Bitmap.Config.ARGB_8888);
        final Paint imagePaint=new Paint(),ui=new Paint(Paint.ANTI_ALIAS_FLAG);
        final RectF rect=new RectF();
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
            if(scaleMode==0){rect.set(0,0,width,height);}
            else{
                float w,h;
                if(scaleMode==1){h=Math.min(height,width*.75f);w=h*4f/3f;}
                else{float fit=Math.min(width/256f,height/240f);float z=fit>=1?(float)Math.floor(fit):fit;w=256*z;h=240*z;}
                rect.set((width-w)/2,(height-h)/2,(width+w)/2,(height+h)/2);
            }
            imagePaint.setFilterBitmap(smooth);
            c.drawBitmap(bitmap,null,rect,imagePaint);
            if(!loaded){text(c,status.isEmpty()?"Выберите ROM в меню":status,width*.5f,height*.45f,dp(16),255);}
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
            if(Math.abs(xx)>1.16f||Math.abs(yy)>1.16f)return 0;
            int bits=0;
            if(xx<-.22f)bits|=1<<6;if(xx>.22f)bits|=1<<7;
            if(yy<-.22f)bits|=1<<4;if(yy>.22f)bits|=1<<5;
            return bits;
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
                int bits=gameBits(e.getX(i),e.getY(i));touches.put(e.getPointerId(i),bits);touch|=bits;
            }
            invalidate();
        }
        @Override public boolean onTouchEvent(MotionEvent e){
            int action=e.getActionMasked(),idx=e.getActionIndex();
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
