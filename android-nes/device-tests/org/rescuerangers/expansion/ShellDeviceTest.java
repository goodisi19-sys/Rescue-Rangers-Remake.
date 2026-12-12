package org.rescuerangers.expansion;

import android.app.Activity;
import android.app.Instrumentation;
import android.content.Intent;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.InputDevice;
import android.view.KeyEvent;
import android.view.MotionEvent;
import android.view.View;
import java.lang.reflect.Field;
import java.lang.reflect.Method;

/** Optional real Android event/lifecycle regression. Uses only synthetic preview. */
public final class ShellDeviceTest extends Instrumentation {
    private Activity activity;
    private Object get(Object target,String name)throws Exception{
        Field f=target.getClass().getDeclaredField(name);f.setAccessible(true);return f.get(target);
    }
    private void set(Object target,String name,Object value)throws Exception{
        Field f=target.getClass().getDeclaredField(name);f.setAccessible(true);f.set(target,value);
    }
    private Object call(Object target,String name,Class<?>[] types,Object... args)throws Exception{
        Method m=target.getClass().getDeclaredMethod(name,types);m.setAccessible(true);return m.invoke(target,args);
    }
    private void check(boolean value,String label){if(!value)throw new AssertionError(label);}
    interface Check {void run()throws Exception;}
    private void main(Check action)throws Exception{
        final Throwable[] error={null};
        runOnMainSync(()->{try{action.run();}catch(Throwable e){error[0]=e;}});
        if(error[0]!=null)throw new AssertionError(error[0]);
        waitForIdleSync();
    }
    private void keys(int code)throws Exception{
        main(()->{activity.dispatchKeyEvent(new KeyEvent(KeyEvent.ACTION_DOWN,code));activity.dispatchKeyEvent(new KeyEvent(KeyEvent.ACTION_UP,code));});
    }
    private void touch(View view,int action,float[][] points){
        int n=points.length;
        MotionEvent.PointerProperties[] props=new MotionEvent.PointerProperties[n];
        MotionEvent.PointerCoords[] coords=new MotionEvent.PointerCoords[n];
        for(int i=0;i<n;i++){
            props[i]=new MotionEvent.PointerProperties();props[i].id=10+i;props[i].toolType=MotionEvent.TOOL_TYPE_FINGER;
            coords[i]=new MotionEvent.PointerCoords();coords[i].x=points[i][0];coords[i].y=points[i][1];coords[i].pressure=1;coords[i].size=1;
        }
        long now=SystemClock.uptimeMillis();
        MotionEvent e=MotionEvent.obtain(now,now,action,n,props,coords,0,0,1,1,0,0,InputDevice.SOURCE_TOUCHSCREEN,0);
        view.dispatchTouchEvent(e);e.recycle();
    }
    private float number(Object view,String method,int index)throws Exception{
        return (Float)call(view,method,new Class<?>[]{int.class},index);
    }
    @Override public void onCreate(Bundle args){super.onCreate(args);start();}
    @Override public void onStart(){
        Bundle result=new Bundle();
        try{
            Intent intent=new Intent(Intent.ACTION_MAIN).setClassName("org.rescuerangers.expansion","org.rescuerangers.expansion.MainActivity").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_CLEAR_TASK);
            activity=startActivitySync(intent);waitForIdleSync();
            keys(KeyEvent.KEYCODE_DPAD_DOWN);keys(KeyEvent.KEYCODE_DPAD_DOWN);keys(KeyEvent.KEYCODE_BUTTON_A);
            main(()->{
                check((Boolean)get(activity,"loaded"),"synthetic cartridge loaded");
                check((Boolean)get(activity,"running"),"game running");
                View screen=(View)get(activity,"screen");
                float x=number(screen,"cx",0),y=number(screen,"cy",0),r=number(screen,"rad",0);
                float[] pad={x+r*.65f,y-r*.65f};
                float[] b={number(screen,"cx",1),number(screen,"cy",1)};
                float[] a={number(screen,"cx",2),number(screen,"cy",2)};
                touch(screen,MotionEvent.ACTION_DOWN,new float[][]{pad});
                touch(screen,MotionEvent.ACTION_POINTER_DOWN|(1<<8),new float[][]{pad,b});
                touch(screen,MotionEvent.ACTION_POINTER_DOWN|(2<<8),new float[][]{pad,b,a});
                check((Integer)get(activity,"touch")==0x191,"actual MotionEvent diagonal+A+B");
                touch(screen,MotionEvent.ACTION_POINTER_UP|(1<<8),new float[][]{pad,b,a});
                check((Integer)get(activity,"touch")==0x190,"individual pointer release");
                touch(screen,MotionEvent.ACTION_CANCEL,new float[][]{pad,a});
                check((Integer)get(activity,"touch")==0,"cancel releases input");
                KeyEvent down=new KeyEvent(1,1,KeyEvent.ACTION_DOWN,KeyEvent.KEYCODE_BUTTON_A,0,0,777,0,0,InputDevice.SOURCE_GAMEPAD);
                activity.dispatchKeyEvent(down);
                check((Boolean)get(activity,"gamepadSeen"),"gamepad auto hide");
                Object physical=get(activity,"physical");
                check((Integer)call(physical,"mask",new Class<?>[0])==256,"gamepad button routing");
                activity.dispatchKeyEvent(new KeyEvent(1,2,KeyEvent.ACTION_UP,KeyEvent.KEYCODE_BUTTON_A,0,0,777,0,0,InputDevice.SOURCE_GAMEPAD));
                touch(screen,MotionEvent.ACTION_DOWN,new float[][]{a});
                check(!(Boolean)get(activity,"gamepadSeen"),"touch restores overlay");
                touch(screen,MotionEvent.ACTION_CANCEL,new float[][]{a});
                call(activity,"stop",new Class<?>[0]);
                call(activity,"store",new Class<?>[0]);
                check("Сохранено".equals(get(activity,"status")),"Android AtomicFile save");
                call(activity,"restore",new Class<?>[0]);
                check("Сохранение загружено".equals(get(activity,"status")),"JNI state restore");
                set(activity,"userPaused",true);
                callActivityOnPause(activity);callActivityOnResume(activity);
                check(!(Boolean)get(activity,"running"),"user pause survives lifecycle");
                set(activity,"userPaused",false);call(activity,"start",new Class<?>[0]);
                callActivityOnPause(activity);check(!(Boolean)get(activity,"running"),"background stops callbacks");
                callActivityOnResume(activity);check((Boolean)get(activity,"running"),"resume starts callbacks");
            });
            result.putString("stream","PASS: Android MotionEvent multitouch/cancel, gamepad routing/auto-hide, AtomicFile/JNI state, pause/resume\n");
            finish(Activity.RESULT_OK,result);
        }catch(Throwable failure){result.putString("stream",android.util.Log.getStackTraceString(failure));finish(Activity.RESULT_CANCELED,result);}
    }
}
