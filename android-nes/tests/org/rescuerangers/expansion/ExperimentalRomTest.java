package org.rescuerangers.expansion;
import java.io.IOException;
import java.util.Arrays;

public final class ExperimentalRomTest {
    private static void check(boolean ok){if(!ok)throw new AssertionError();}
    private static void reject(byte[] src,byte[] patch)throws Exception{
        try{ExperimentalRom.applyRecords(src,patch);throw new AssertionError("Invalid patch accepted");}
        catch(IOException expected){}
    }
    public static void main(String[] args)throws Exception{
        byte[] source=new byte[64];
        byte[] patch={80,65,84,67,72,0,0,16,0,2,7,9,69,79,70};
        byte[] result=ExperimentalRom.applyRecords(source,patch);
        check(result[16]==7&&result[17]==9&&source[16]==0&&source[17]==0);
        check(result.length==source.length);
        for(int i=0;i<64;i++)if(i!=16&&i!=17)check(result[i]==0);
        byte[] header=patch.clone();header[7]=15;reject(source,header);
        byte[] beyond=patch.clone();beyond[7]=63;reject(source,beyond);
        byte[] zero=patch.clone();zero[9]=0;reject(source,zero);
        reject(source,Arrays.copyOf(patch,patch.length-1));
        reject(source,Arrays.copyOf(patch,patch.length+1));
        byte[] overlap={80,65,84,67,72,0,0,16,0,2,7,9,0,0,17,0,1,1,69,79,70};
        reject(source,overlap);
        check(!ExperimentalRom.saveName(RomData.SHA).equals(ExperimentalRom.saveName(ExperimentalRom.EXPECTED)));
        try{ExperimentalRom.apply(source,patch);throw new AssertionError("Wrong ROM accepted");}catch(IOException expected){}
        try{ExperimentalRom.saveName("../bad");throw new AssertionError("Unsafe path accepted");}catch(IllegalArgumentException expected){}
        byte[] expanded=new byte[RomData.EXPANSION_SIZE];
        byte[] prefix={78,69,83,26,16,16,16,8};
        System.arraycopy(prefix,0,expanded,0,prefix.length);
        String hash=RomData.sha(expanded);
        RomData.validateExpansion(expanded,hash);
        expanded[0]=0;
        try{RomData.validateExpansion(expanded,RomData.sha(expanded));throw new AssertionError("Bad header accepted");}
        catch(IOException expected){}
        expanded[0]=78;
        expanded[100]=1;
        try{RomData.validateExpansion(expanded,hash);throw new AssertionError("Bad asset digest accepted");}
        catch(IOException expected){}
        System.out.println("PASS: strict IPS parsing, immutable source, save isolation, malformed inputs and ROM validation");
    }
}
