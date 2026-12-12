package org.rescuerangers.expansion;
final class DisplayGeometry {
    static float[] bounds(int width,int height,int mode){
        float[] result=new float[4];bounds(width,height,mode,result);return result;
    }
    static void bounds(int width,int height,int mode,float[] result){
        float w=width,h=height;
        if(mode==1){h=Math.min(height,width*.75f);w=h*4/3;}
        else if(mode==2){float fit=Math.min(width/256f,height/240f);float s=fit>=1?(float)Math.floor(fit):fit;w=256*s;h=240*s;}
        float x=(width-w)/2,y=(height-h)/2;
        if(mode==2&&width>=256&&height>=240){x=(float)Math.floor(x);y=(float)Math.floor(y);}
        result[0]=x;result[1]=y;result[2]=x+w;result[3]=y+h;
    }
}
