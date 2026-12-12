package org.rescuerangers.expansion;

/** PAL clock independent of display refresh; never replays an unbounded backlog. */
final class FrameClock {
    private long next=Long.MIN_VALUE;
    boolean discontinuity;
    int frames(long now,long interval){
        if(interval<=0)throw new IllegalArgumentException("interval");
        discontinuity=next!=Long.MIN_VALUE&&now-next>interval*3;
        if(next==Long.MIN_VALUE||discontinuity)next=now;
        int count=0;
        while(now>=next&&count<3){count++;next+=interval;}
        return count;
    }
    void reset(){next=Long.MIN_VALUE;}
}
