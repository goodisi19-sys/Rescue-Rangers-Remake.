package org.rescuerangers.expansion;

/** Private, in-memory sound cartridge. Executes the stock PAL driver, not a reconstruction. */
final class SoundRom {
    static final int PATCH = 16 + 7 * 16384 + 0x3ef0;
    static final int RESET = 16 + 7 * 16384 + 0x3ffc;
    static final int CUE_OFFSET = 100;
    // 6502 reset: wait for PPU, clear RAM/APU, initialize MMC1 with stock
    // routines $C272/$C2C5, select bank 6, command via $CE20, then poll
    // for VBlank at $FF58. Virtual NES A queues native landing command $72
    // through $F0 just before the stock update, leaving the music latch alone.
    static final String HARNESS = "78d8a2ff9aa9008d00208d01202c02202c022010fb2c022010fba900aa95009d00019d00029d00039d00049d00059d00069d0007e8d0e6a2ff9aa213a9009d0040ca10faa9088d01408d0540a98f8d1540a9c08d1740a9808d00802072c2a90620c5c2a9002020ce"
        + "2c022010fba9018d16404a8d1640ad16402901f004a97285f02000804c58ff";
    private SoundRom() {}
    static boolean supported(int cue) {
        return (cue>=1 && cue<=0x0f) || cue==0x10 || (cue>=0x17 && cue<=0x1f);
    }
    static byte[] create(byte[] original, int cue) throws Exception {
        RomData.validate(original);
        if (!supported(cue)) throw new IllegalArgumentException("Unverified music command");
        byte[] image=original.clone();
        int n=HARNESS.length()/2;
        for(int i=0;i<n;i++) {
            if ((image[PATCH+i]&255)!=255) throw new IllegalArgumentException("Sound harness padding occupied");
            image[PATCH+i]=(byte)Integer.parseInt(HARNESS.substring(i*2,i*2+2),16);
        }
        image[PATCH+CUE_OFFSET]=(byte)cue;
        image[RESET]=(byte)0xf0;
        image[RESET+1]=(byte)0xfe;
        return image;
    }
}
