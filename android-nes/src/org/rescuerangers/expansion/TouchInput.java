package org.rescuerangers.expansion;
import java.util.HashMap;
final class TouchInput {
    private final HashMap<Integer,Integer> pointers=new HashMap<>();
    void set(int pointer,int bits){pointers.put(pointer,bits);}
    void remove(int pointer){pointers.remove(pointer);}
    void clear(){pointers.clear();}
    int mask(){int bits=0;for(int value:pointers.values())bits|=value;return bits;}
    static int direction(float x,float y){
        if(Math.abs(x)>1.16f||Math.abs(y)>1.16f)return 0;
        return (x<-.22f?1<<6:x>.22f?1<<7:0)|(y<-.22f?1<<4:y>.22f?1<<5:0);
    }
}
