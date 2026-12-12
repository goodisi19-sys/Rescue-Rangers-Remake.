package org.rescuerangers.expansion;

/** Bounded PCM FIFO. Partial and zero writes preserve all remaining samples. */
final class PcmQueue {
    interface Sink { int write(short[] data,int offset,int count); }
    private final short[] data;
    private int head,size;
    PcmQueue(int capacity){if(capacity<1)throw new IllegalArgumentException();data=new short[capacity];}
    int size(){return size;}
    void clear(){head=size=0;}
    boolean offer(short[] source,int count){
        if(count<0||count>source.length)throw new IllegalArgumentException();
        if(count>data.length-size)return false;
        for(int i=0;i<count;i++)data[(head+size+i)%data.length]=source[i];
        size+=count;return true;
    }
    int drain(Sink sink){
        for(int attempt=0;size>0&&attempt<4;attempt++){
            int count=Math.min(size,data.length-head);
            int written=sink.write(data,head,count);
            if(written<=0)return written;
            if(written>count)throw new IllegalStateException("Invalid PCM sink result");
            head=(head+written)%data.length;size-=written;
        }
        return 0;
    }
}
