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

public final class MainActivity extends Activity {
    static { System.loadLibrary("retro"); System.loadLibrary("nesbridge"); }
    private static native boolean loadCore(byte[] rom,String dir);
    private static native int rate();
    private static native double fps();
    private static native int step(int keys,int secondKeys,int[] pixels,short[] sound);
    private static native byte[] saveCore();
    private static native boolean restoreCore(byte[] state);
    private static native void close();
    private static final int REQUEST_ROM=10, REQUEST_PATCH=11;
    private static final String CRT_FILTER_KEY = "display_crt_filter";
    private static final String TOUCH_OPACITY_KEY = "touch_opacity_percent";
    private static final int MIN_TOUCH_OPACITY = 20;
    private static final int MAX_TOUCH_OPACITY = 100;
    private static final String TOUCH_HEIGHT_KEY = "touch_height_dp";
    private static final String TOUCH_OFFSET_KEY = "touch_offset_dp";
    private static final int DEFAULT_TOUCH_HEIGHT = 54;
    private final int[] pixels=new int[256*240];
    private final short[] sound=new short[16384];
    private final PhysicalInput physical=new PhysicalInput();
    private final InputManager.InputDeviceListener inputListener=new InputManager.InputDeviceListener(){
        @Override public void onInputDeviceAdded(int id){}
        @Override public void onInputDeviceChanged(int id){}
        @Override public void onInputDeviceRemoved(int id){physical.remove(id);}
    };
    private InputManager inputManager;
    private int touch=0;
    private AudioTrack audio;
    private boolean running=false,loaded=false,resumed=false;
    private long nextFrame=0;
    private long frameIntervalNs=20_000_000L;
    private Screen screen;
    private LinearLayout controls;
    private TextView status;
    private String activeHash=RomData.SHA;
    private boolean privateBundle=false;
    private String campaignLabel(){
        if(activeHash.equals(RomData.SHA))return "Классическая кампания";
        if(activeHash.equals(ExperimentalRom.EXPECTED))return "Экспериментальная карта";
        return "Операция «Золотой ход»";
    }
    private final Choreographer.FrameCallback tick=new Choreographer.FrameCallback(){
        @Override public void doFrame(long t){
            if(!running)return;
            if(nextFrame==0||t-nextFrame>4*frameIntervalNs)nextFrame=t;
            int n=0;
            while(t>=nextFrame&&n++<3){
                int keys=touch|physical.mask(0);
                int count=step(keys,physical.mask(1),pixels,sound);
                if(audio!=null&&count>0)audio.write(sound,0,count,AudioTrack.WRITE_NON_BLOCKING);
                nextFrame+=frameIntervalNs;
            }
            if(n>0)screen.update();
            Choreographer.getInstance().postFrameCallback(this);
        }
    };
    @Override public void onCreate(Bundle b){
        super.onCreate(b);
        inputManager=(InputManager)getSystemService(Context.INPUT_SERVICE);
        if(inputManager!=null)inputManager.registerInputDeviceListener(inputListener,null);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        immersive();
        LinearLayout root=new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(Color.BLACK);
        root.setMotionEventSplittingEnabled(true);
        LinearLayout bar=new LinearLayout(this);
        bar.setGravity(Gravity.CENTER_VERTICAL);
        root.addView(bar,new LinearLayout.LayoutParams(-1,-2));
        try{privateBundle=getAssets().list("private-game").length>0;}
        catch(IOException ignored){}
        if(!privateBundle)button(bar,"ROM",v->pick(REQUEST_ROM));
        button(bar,"Режим",v->chooseMode());
        button(bar,"Сохранить",v->store());
        button(bar,"Загрузить",v->restore());
        button(bar,"Кнопки",v->configureTouchControls());
        button(bar,"Экран",v->configureDisplay());
        button(bar,"Пауза",v->{
            if(running){stop();status.setText("Пауза");}
            else if(loaded&&resumed){start();status.setText(campaignLabel());}
        });
        status=new TextView(this);
        status.setTextColor(Color.WHITE);
        status.setTextSize(13);
        status.setText("Откройте оригинальный ROM");
        bar.addView(status,new LinearLayout.LayoutParams(0,-2,1));
        screen=new Screen();
        root.addView(screen,new LinearLayout.LayoutParams(-1,0,1));
        controls=new LinearLayout(this);
        controls.setGravity(Gravity.CENTER);
        controls.setMotionEventSplittingEnabled(true);
        root.addView(controls,new LinearLayout.LayoutParams(-1,-2));
        pad(controls,"◀",6);pad(controls,"▶",7);pad(controls,"▲",4);pad(controls,"▼",5);
        pad(controls,"SELECT",2);pad(controls,"START",3);
        pad(controls,"B",0);pad(controls,"A",8);
        applySavedTouchControls();
        setContentView(root);
        File f=romFile().getBaseFile();
        if(privateBundle||f.isFile()){
            try{open(original());}
            catch(Exception e){showError(e);}
        }
    }
    private AtomicFile romFile(){return new AtomicFile(new File(getFilesDir(),"original-europe.nes"));}
    private AtomicFile stateFile(){
        String name=activeHash.equals(RomData.SHA)||activeHash.equals(ExperimentalRom.EXPECTED)
            ? ExperimentalRom.saveName(activeHash) : "expansion-42058b8d-"+activeHash+".state";
        return new AtomicFile(new File(getFilesDir(),name));
    }
    private void write(AtomicFile f,byte[] data)throws IOException{
        FileOutputStream out=null;
        try{out=f.startWrite();out.write(data);f.finishWrite(out);}
        catch(IOException e){if(out!=null)f.failWrite(out);throw e;}
    }
    private void immersive(){
        getWindow().getDecorView().setSystemUiVisibility(5894);
    }
    @Override public void onWindowFocusChanged(boolean hasFocus){
        super.onWindowFocusChanged(hasFocus);
        if(hasFocus)immersive();
        else clearInputs();
    }
    private void button(LinearLayout row,String title,View.OnClickListener cb){
        Button b=new Button(this);b.setText(title);b.setAllCaps(false);b.setTextSize(12);
        b.setMinWidth(0);b.setMinimumWidth(0);b.setPadding(6,0,6,0);
        b.setOnClickListener(cb);row.addView(b,new LinearLayout.LayoutParams(-2,-2));
    }
    private void pad(LinearLayout row,String title,int bit){
        Button b=new Button(this);b.setText(title);b.setTextSize(13);b.setMinWidth(0);b.setMinimumWidth(0);
        b.setPadding(0,0,0,0);b.setFocusable(false);
        row.addView(b,new LinearLayout.LayoutParams(0,dp(54),1));
        b.setOnTouchListener((v,e)->{
            switch(e.getActionMasked()){
                case MotionEvent.ACTION_DOWN: touch|=1<<bit;v.setPressed(true);return true;
                case MotionEvent.ACTION_UP:
                case MotionEvent.ACTION_CANCEL:touch&=~(1<<bit);v.setPressed(false);return true;
                default:return true;
            }
        });
    }
    private int dp(int n){return Math.round(n*getResources().getDisplayMetrics().density);}
    private void configureDisplay() {
        CheckBox crtFilter = new CheckBox(this);
        crtFilter.setText("CRT-фильтр при масштабе от 2×");
        crtFilter.setChecked(screen.crtFilter);
        LinearLayout content = new LinearLayout(this);
        content.setPadding(dp(24), dp(12), dp(24), 0);
        content.addView(crtFilter);
        new AlertDialog.Builder(this)
            .setTitle("Экран")
            .setView(content)
            .setPositiveButton("Сохранить", (dialog, which) -> {
                boolean enabled = crtFilter.isChecked();
                getPreferences(MODE_PRIVATE).edit().putBoolean(CRT_FILTER_KEY, enabled).apply();
                screen.crtFilter = enabled;
                screen.invalidate();
            })
            .setNegativeButton("Отмена", null)
            .show();
    }

    private int touchPreference(String key, int fallback, int min, int max) {
        int saved = getPreferences(MODE_PRIVATE).getInt(key, fallback);
        return Math.max(min, Math.min(max, saved));
    }

    private void applyTouchControls(int opacity, int height, int offset) {
        controls.setAlpha(opacity / 100f);
        for (int i = 0; i < controls.getChildCount(); i++) {
            View button = controls.getChildAt(i);
            ViewGroup.LayoutParams params = button.getLayoutParams();
            params.height = dp(height);
            button.setLayoutParams(params);
        }
        LinearLayout.LayoutParams row = (LinearLayout.LayoutParams) controls.getLayoutParams();
        row.bottomMargin = dp(offset);
        controls.setLayoutParams(row);
    }

    private void applySavedTouchControls() {
        applyTouchControls(
            touchPreference(TOUCH_OPACITY_KEY, MAX_TOUCH_OPACITY, MIN_TOUCH_OPACITY, MAX_TOUCH_OPACITY),
            touchPreference(TOUCH_HEIGHT_KEY, DEFAULT_TOUCH_HEIGHT, 40, 76),
            touchPreference(TOUCH_OFFSET_KEY, 0, 0, 32)
        );
    }

    private SeekBar touchSetting(
        LinearLayout content, String label, int current, int min, int max, String unit
    ) {
        TextView value = new TextView(this);
        value.setText(label + " · " + current + unit);
        content.addView(value);

        SeekBar slider = new SeekBar(this);
        slider.setContentDescription(label);
        slider.setMax(max - min);
        slider.setProgress(current - min);
        slider.setTag(value);
        content.addView(slider);
        return slider;
    }

    private void configureTouchControls() {
        ScrollView scroll = new ScrollView(this);
        LinearLayout content = new LinearLayout(this);
        content.setOrientation(LinearLayout.VERTICAL);
        content.setPadding(dp(24), dp(12), dp(24), dp(12));
        scroll.addView(content);

        SeekBar opacity = touchSetting(content, "Непрозрачность",
            touchPreference(TOUCH_OPACITY_KEY, MAX_TOUCH_OPACITY, MIN_TOUCH_OPACITY, MAX_TOUCH_OPACITY),
            MIN_TOUCH_OPACITY, MAX_TOUCH_OPACITY, "%");
        SeekBar height = touchSetting(content, "Высота кнопок",
            touchPreference(TOUCH_HEIGHT_KEY, DEFAULT_TOUCH_HEIGHT, 40, 76), 40, 76, " dp");
        SeekBar offset = touchSetting(content, "Отступ снизу",
            touchPreference(TOUCH_OFFSET_KEY, 0, 0, 32), 0, 32, " dp");

        SeekBar.OnSeekBarChangeListener preview = new SeekBar.OnSeekBarChangeListener() {
            @Override public void onProgressChanged(SeekBar bar, int progress, boolean fromUser) {
                int opacityPercent = MIN_TOUCH_OPACITY + opacity.getProgress();
                int heightDp = 40 + height.getProgress();
                int offsetDp = offset.getProgress();
                ((TextView) opacity.getTag()).setText("Непрозрачность · " + opacityPercent + "%");
                ((TextView) height.getTag()).setText("Высота кнопок · " + heightDp + " dp");
                ((TextView) offset.getTag()).setText("Отступ снизу · " + offsetDp + " dp");
                applyTouchControls(opacityPercent, heightDp, offsetDp);
            }

            @Override public void onStartTrackingTouch(SeekBar bar) {}
            @Override public void onStopTrackingTouch(SeekBar bar) {}
        };
        opacity.setOnSeekBarChangeListener(preview);
        height.setOnSeekBarChangeListener(preview);
        offset.setOnSeekBarChangeListener(preview);

        new AlertDialog.Builder(this)
            .setTitle("Сенсорные кнопки")
            .setView(scroll)
            .setPositiveButton("Сохранить", (dialog, which) -> getPreferences(MODE_PRIVATE).edit()
                .putInt(TOUCH_OPACITY_KEY, MIN_TOUCH_OPACITY + opacity.getProgress())
                .putInt(TOUCH_HEIGHT_KEY, 40 + height.getProgress())
                .putInt(TOUCH_OFFSET_KEY, offset.getProgress())
                .apply())
            .setNegativeButton("Отмена", null)
            .setOnDismissListener(dialog -> applySavedTouchControls())
            .show();
    }
    private byte[] original()throws Exception{
        InputStream input=privateBundle?getAssets().open("private-game/original.nes"):romFile().openRead();
        byte[] data=RomData.read(input,RomData.SIZE);
        RomData.validate(data);return data;
    }
    private void chooseMode(){
        String other=privateBundle?"Операция «Золотой ход»":"Проверенная экспериментальная карта (IPS)";
        new android.app.AlertDialog.Builder(this).setTitle("Режим игры").setItems(new String[]{"Классическая кампания",other},(d,which)->{
            if(which==1&&!privateBundle){pick(REQUEST_PATCH);return;}
            try{
                if(which==0){open(original());return;}
                byte[] data=RomData.read(getAssets().open("private-game/expansion.nes"),RomData.EXPANSION_SIZE);
                byte[] hash=RomData.read(getAssets().open("private-game/expansion.sha256"),64);
                RomData.validateExpansion(data,new String(hash,StandardCharsets.US_ASCII));
                openVerified(data,RomData.sha(data));
            }catch(Exception e){showError(e);}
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
        openVerified(data,nextHash);
    }
    private void openVerified(byte[] data,String nextHash)throws Exception{
        stop();releaseAudio();loaded=false;
        if(!loadCore(data,getFilesDir().getAbsolutePath()))throw new IOException("Ядро не смогло открыть ROM в режиме PAL");
        frameIntervalNs=Math.round(1_000_000_000d/fps());
        activeHash=nextHash;loaded=true;status.setText(campaignLabel());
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
        if(audio==null)status.setText(campaignLabel()+" • без звука");
        if(resumed)start();
    }
    private void releaseAudio(){if(audio!=null){audio.release();audio=null;}}
    private void clearInputs(){touch=0;physical.clear();}
    private void start(){
        if(!loaded||running||!resumed)return;
        running=true;nextFrame=0;
        if(audio!=null)audio.play();
        Choreographer.getInstance().postFrameCallback(tick);
    }
    private void stop(){
        running=false;Choreographer.getInstance().removeFrameCallback(tick);
        clearInputs();nextFrame=0;
        if(audio!=null){audio.pause();audio.flush();}
    }
    private void store(){
        if(!loaded)return;
        try{byte[] s=saveCore();if(s==null)throw new IOException("Сохранение недоступно");write(stateFile(),s);status.setText("Сохранено");}
        catch(Exception e){showError(e);}
    }
    private void restore(){
        if(!loaded)return;
        try{
            byte[] s=RomData.read(stateFile().openRead(),4*1024*1024);
            clearInputs();
            if(!restoreCore(s))throw new IOException("Несовместимое сохранение");
            if(audio!=null){audio.pause();audio.flush();if(running)audio.play();}
            status.setText("Сохранение загружено");
        }catch(Exception e){showError(e);}
    }
    private void showError(Exception e){status.setText(e.getMessage()==null?"Ошибка":e.getMessage());}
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
        int bit=keyBit(e.getKeyCode());
        if(bit<0||!loaded)return super.dispatchKeyEvent(e);
        int key=e.getKeyCode();
        if(e.getAction()==KeyEvent.ACTION_DOWN&&running)physical.press(e.getDeviceId(),key,1<<bit);
        else if(e.getAction()==KeyEvent.ACTION_UP)physical.release(e.getDeviceId(),key);
        return true;
    }
    @Override public boolean onGenericMotionEvent(MotionEvent e){
        if((e.getSource()&InputDevice.SOURCE_JOYSTICK)==InputDevice.SOURCE_JOYSTICK&&e.getAction()==MotionEvent.ACTION_MOVE&&running){
            float x=e.getAxisValue(MotionEvent.AXIS_X),y=e.getAxisValue(MotionEvent.AXIS_Y);
            float hx=e.getAxisValue(MotionEvent.AXIS_HAT_X),hy=e.getAxisValue(MotionEvent.AXIS_HAT_Y);
            if(Math.abs(hx)>.5f)x=hx;if(Math.abs(hy)>.5f)y=hy;
            physical.axes(e.getDeviceId(),(x<-.5f?1<<6:x>.5f?1<<7:0)|(y<-.5f?1<<4:y>.5f?1<<5:0));return true;
        }
        return super.onGenericMotionEvent(e);
    }
    private final class Screen extends View{
        final Bitmap bitmap=Bitmap.createBitmap(256,240,Bitmap.Config.ARGB_8888);
        final Paint paint=new Paint();
        final RectF rect=new RectF();
        final Paint scanlinePaint = new Paint();
        private boolean crtFilter = getPreferences(MODE_PRIVATE).getBoolean(CRT_FILTER_KEY, false);
        private int scanlineScale;

        Screen() {
            super(MainActivity.this);
            paint.setFilterBitmap(false);
            scanlinePaint.setFilterBitmap(false);
        }
        void update(){bitmap.setPixels(pixels,0,256,0,0,256,240);invalidate();}
        @Override protected void onDraw(Canvas c){
            super.onDraw(c);c.drawColor(Color.BLACK);
            float fit=Math.min(getWidth()/256f,getHeight()/240f);
            float s=fit>=1?(float)Math.floor(fit):fit;
            float w=256*s,h=240*s;
            float left = (getWidth() - w) / 2;
            float top = (getHeight() - h) / 2;
            if (s >= 1) {
                left = (float) Math.floor(left);
                top = (float) Math.floor(top);
            }
            rect.set(left, top, left + w, top + h);
            c.drawBitmap(bitmap,null,rect,paint);
            if (crtFilter && s >= 2) {
                drawScanlines(c, (int) s);
            }
        }

        private void drawScanlines(Canvas canvas, int scale) {
            if (scanlineScale != scale) {
                Bitmap pattern = Bitmap.createBitmap(1, scale, Bitmap.Config.ARGB_8888);
                pattern.setPixel(0, scale - 1, 0x40000000);
                scanlinePaint.setShader(
                    new BitmapShader(pattern, Shader.TileMode.REPEAT, Shader.TileMode.REPEAT)
                );
                scanlineScale = scale;
            }
            int saveCount = canvas.save();
            canvas.translate(rect.left, rect.top);
            canvas.drawRect(0, 0, rect.width(), rect.height(), scanlinePaint);
            canvas.restoreToCount(saveCount);
        }
    }
}
