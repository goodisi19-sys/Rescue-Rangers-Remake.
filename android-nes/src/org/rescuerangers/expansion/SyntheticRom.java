package org.rescuerangers.expansion;
import java.util.Arrays;
/** Original public test cartridge. Contains no game assets or commercial code.
 * MMC1/CHR ROM: striped palette changes with A, with a quiet pulse test tone. */
final class SyntheticRom {
    static final String HASH=hash();
    private static String hash(){try{return RomData.sha(create());}catch(Exception e){throw new IllegalStateException(e);}}
    static byte[] create(){
        byte[] rom=new byte[262160];
        byte[] header={78,69,83,26,8,16,16,8,0,0,0,0,1,0,0,0};
        System.arraycopy(header,0,rom,0,16);
        Arrays.fill(rom,16,16+131072,(byte)0xea);
        String hex="78d8a2ff9aa9008d00208d01208d15402c022010fba9008d06208d0620a210a000988d0720c8d0f9cad0f6a9208d0620a9008d0620a204a000a9008d0720c8d0f8cad0f5a9018d1540a9b28d0040a9fd8d0240a9088d03402c022010fba9008d0120a9018d1640a9008d1640ad164029018500a93f8d0620a9008d0620a500f005a9284c88c0a9128d0720a9288d0720a9308d0720a90f8d0720a9008d05208d0520a90a8d01204c58c0";
        for(int i=0;i<hex.length()/2;i++)rom[16+7*16384+i]=(byte)Integer.parseInt(hex.substring(i*2,i*2+2),16);
        for(int i=16+131072-6;i<16+131072;i+=2){rom[i]=0;rom[i+1]=(byte)0xc0;}
        for(int i=16+131072;i<rom.length;i++)rom[i]=(byte)((i%16<8)?0xf0:0x00);
        return rom;
    }
}
