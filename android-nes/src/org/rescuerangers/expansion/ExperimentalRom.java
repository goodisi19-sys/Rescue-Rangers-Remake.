package org.rescuerangers.expansion;

import java.io.IOException;
import java.util.Arrays;

final class ExperimentalRom {
    // Only the locally verified first-screen experiment; never accept arbitrary IPS.
    static final String EXPECTED="66882e2a466ba9025e44fa1a7210d380150c37aca05f79f188cd9407a0e6cb4b";
    static final int PATCH_LIMIT=4096;
    static byte[] apply(byte[] original,byte[] patch)throws Exception{
        RomData.validate(original);
        byte[] result=applyRecords(original,patch);
        if(!EXPECTED.equals(RomData.sha(result)))throw new IOException("Этот патч не входит в проверенные эксперименты");
        return result;
    }
    static byte[] applyRecords(byte[] original,byte[] patch)throws IOException{
        if(patch.length<8||patch.length>PATCH_LIMIT||patch[0]!=80||patch[1]!=65||patch[2]!=84||patch[3]!=67||patch[4]!=72)throw bad();
        byte[] out=original.clone();
        int i=5,end=16;
        while(i+3<=patch.length){
            if(patch[i]==69&&patch[i+1]==79&&patch[i+2]==70){
                if(i+3!=patch.length)throw bad();
                return out;
            }
            if(i+5>patch.length)throw bad();
            int pos=((patch[i]&255)<<16)|((patch[i+1]&255)<<8)|(patch[i+2]&255);
            int len=((patch[i+3]&255)<<8)|(patch[i+4]&255);
            i+=5;
            if(len==0||pos<end||pos>out.length||len>out.length-pos||len>patch.length-i)throw bad();
            System.arraycopy(patch,i,out,pos,len);
            i+=len;end=pos+len;
        }
        throw bad();
    }
    static String saveName(String hash){
        if(!hash.matches("[a-f0-9]{64}"))throw new IllegalArgumentException("Invalid ROM hash");
        return hash.equals(RomData.SHA)?"classic-42058b8d.state":"experimental-42058b8d-"+hash+".state";
    }
    private static IOException bad(){return new IOException("Повреждённый или неподдерживаемый IPS");}
    private ExperimentalRom(){}
}
