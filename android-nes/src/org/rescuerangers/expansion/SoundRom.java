package org.rescuerangers.expansion;

/** Private, in-memory sound cartridge. Executes the stock PAL driver, not a reconstruction. */
final class SoundRom {
    static final int PATCH = 16 + 7 * 16384 + 0x3ef0;
    static final int RESET = 16 + 7 * 16384 + 0x3ffc;
    static final int CUE_OFFSET = 100;
    // 6502 reset: wait for PPU, clear RAM/APU, initialize MMC1 with stock
    // routines $C272/$C2C5, select bank 6, command via $CE20, then poll
    // one VBlank per frame and call stock bank-6 sound update at $8000.
    static final String HARNESS = "78d8a2ff9aa9008d00208d01202c02202c022010fb2c022010fba900aa95009d00019d00029d00039d00049d00059d00069d0007e8d0e6a2ff9aa213a9009d0040ca10faa9088d01408d0540a98f8d1540a9c08d1740a9808d00802072c2a90620c5c2a9002020ce2c022010fb200080adff07f00a48a9008dff07682031ce4c58ff";
    // $07ff is a private mailbox in the isolated sound-only cartridge.
    // After each original driver update, consume a pending command via $CE31.
    private SoundRom() {}
    static boolean supportedEffect(int cue) {
        return cue==0x22||cue==0x24||cue==0x25||cue==0x2d||cue==0x32||cue==0x52||cue==0x72;
    }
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
