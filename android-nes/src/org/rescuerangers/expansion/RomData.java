package org.rescuerangers.expansion;

import java.security.MessageDigest;
import java.io.*;

final class RomData {
    static final int SIZE=262160;
    static final int EXPANSION_SIZE=393232;
    static final String SHA="317343b30d1795355f87cd630baf798c9d32f2635d1ceac4fb6b951b00df62da";
    static byte[] read(InputStream input,int max) throws IOException {
        if(input==null) throw new IOException("Не удалось открыть файл");
        try(InputStream in=input; ByteArrayOutputStream out=new ByteArrayOutputStream()){
            byte[] buf=new byte[8192]; int n;
            while((n=in.read(buf))!=-1){
                if(n>max-out.size())throw new IOException("Файл слишком большой");
                out.write(buf,0,n);
            }
            return out.toByteArray();
        }
    }
    static String sha(byte[] b) throws Exception {
        byte[] d=MessageDigest.getInstance("SHA-256").digest(b);
        StringBuilder s=new StringBuilder(64);
        for(byte v:d){int x=v&255;s.append(Character.forDigit(x>>4,16)).append(Character.forDigit(x&15,16));}
        return s.toString();
    }
    static void validate(byte[] b) throws Exception {
        if(b.length!=SIZE || !SHA.equals(sha(b)))
            throw new IOException("Нужен оригинальный Chip 'n Dale Rescue Rangers 2 (Europe).nes");
    }
    static void validateExpansion(byte[] data,String expected) throws Exception {
        if(data.length!=EXPANSION_SIZE || !expected.matches("[0-9a-f]{64}") || !expected.equals(sha(data))
                || data[0]!='N' || data[1]!='E' || data[2]!='S' || data[3]!=26
                || data[4]!=16 || data[5]!=16 || data[6]!=16 || data[7]!=8)
            throw new IOException("Повреждённая локальная сборка дополнения");
    }
    private RomData(){}
}
