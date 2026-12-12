package org.rescuerangers.expansion;
final class StateSlots {
    static String name(String hash){
        if(hash==null||!hash.matches("[0-9a-f]{64}"))throw new IllegalArgumentException("ROM hash");
        if(hash.equals(RomData.SHA)||hash.equals(ExperimentalRom.EXPECTED))return ExperimentalRom.saveName(hash);
        return "expansion-42058b8d-"+hash+".state";
    }
}
