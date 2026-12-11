; Synthetic cartridge driver for the native campaign engine.
;
; This is test infrastructure, not game code.  It reproduces the original
; loader contract precisely enough to execute the engine end to end on a
; mapper-1 cartridge without a commercial ROM:
;
;   * $C2C5  native mapper routine (five serial MMC1 writes, bank shadow $26)
;   * $D5D7  native sublevel completion (increment step, reset stack, reload)
;   * $FEF0  the engine fixed-bank stubs under test
;
; It walks the whole campaign by synthesising the controller position that the
; current segment's trigger expects, then lets the engine transition.  Visited
; steps, config flags, screen counts and a screen-data checksum are logged in
; RAM so the host test can compare them with the compiled campaign.

; --- zero page scratch used by this test only ------------------------------
CFG_LO      = $00
CFG_HI      = $01
DATA_LO     = $02
DATA_HI     = $03

STEP        = $73
AREA        = $72
CAMERA_X    = $13
PLAYER_X    = $C0
PLAYER_FOOT_Y = $C2
GAME_STATE  = $40
BANK_SHADOW = $26
MAPPER_LOCK = $27

SCENARIO    = $0500
DONE        = $0501
STARTED     = $0502
SUM_LO      = $0602
SUM_HI      = $0603

LOG_STEP    = $0400
LOG_FLAGS   = $0440
LOG_SCREENS = $0480
LOG_SUM_LO  = $04C0
LOG_SUM_HI  = $0520

ZP_SCREEN_LO_D = $0E
ZP_SCREEN_HI_D = $0F

        .org $C000
reset:
        sei
        cld
        ldx #$FF
        txs
        lda #0
        sta $2000
        sta $2001
        lda STARTED
        beq .start
        lda #1
        sta DONE
.halt:
        jmp .halt
.start:
        lda #1
        sta STARTED
        lda #$0C                ; MMC1 control: PRG mode 3, 8 KiB CHR
        jsr mmc1_control
        lda #0
        sta AREA
        sta STEP
        sta BANK_SHADOW
        sta MAPPER_LOCK
        sta CAMERA_X
        sta PLAYER_X
        sta PLAYER_FOOT_Y
        lda #4
        sta GAME_STATE
        ; A stock title config remains in bank 2 even when AREA is zero.
        lda #$B9
        sta CFG_HI
        jsr fx_config_bank
        lda BANK_SHADOW
        sta $0649
        ; decode the eight engine screen-slot addresses once
        lda #13
        jsr $C2C5
        ldx #0
.slotcheck:
        lda SLOT_TABLE_HI,x
        sta ZP_SCREEN_HI_D
        lda SLOT_TABLE_LO,x
        sta ZP_SCREEN_LO_D
        stx $060D
        txa
        jsr ENG_SCREEN_SLOT
        ldx $060D
        sta $0620,x
        inx
        cpx #8
        bne .slotcheck
        lda #0
        jsr $C2C5
        ; no-trigger tick: bank 2 must be restored, registers and step preserved
        lda #2
        jsr $C2C5
        lda #4
        sta GAME_STATE
        lda #0
        sta AREA
        sta STEP
        sta CAMERA_X
        sta PLAYER_X
        lda #$11
        ldx #$22
        ldy #$33
        jsr FX_TICK
        sta $0641
        stx $0642
        sty $0643
        php
        pla
        sta $0644
        lda BANK_SHADOW
        sta $0645
        lda STEP
        sta $0646
        lda #0
        jsr $C2C5
        ; screen hook: packed slot 3, cell 5 (page 3 of the first segment)
        lda #SLOT3 & $FF
        sta ZP_SCREEN_LO_D
        lda #SLOT3 >> 8
        sta ZP_SCREEN_HI_D
        ldy #5
        jsr FX_SCREEN
        sta $0630
        stx $0631
        sty $0634
        ; screen hook fallback: original address with bank 2 selected
        lda #2
        jsr $C2C5
        lda #$00
        sta ZP_SCREEN_LO_D
        lda #$90
        sta ZP_SCREEN_HI_D
        ldy #3
        jsr FX_SCREEN
        sta $0632
        stx $0633
        sty $0635
        lda #0
        jsr $C2C5
        jmp loader

SLOT_TABLE_LO:
        .byte SLOT0 & $FF, SLOT1 & $FF, SLOT2 & $FF, SLOT3 & $FF
        .byte SLOT4 & $FF, SLOT5 & $FF, SLOT6 & $FF, SLOT7 & $FF
SLOT_TABLE_HI:
        .byte SLOT0 >> 8, SLOT1 >> 8, SLOT2 >> 8, SLOT3 >> 8
        .byte SLOT4 >> 8, SLOT5 >> 8, SLOT6 >> 8, SLOT7 >> 8

; --- loader: selector, config bank, config metadata, screen checksum ------
loader:
        ldx $060B
        inc $060B
        stx $060C
        lda STEP
        sta LOG_STEP,x
        jsr fx_selector         ; A=lo, Y=hi config pointer
        sta CFG_LO
        sty CFG_HI
        jsr fx_config_bank      ; select the config bank
        ldy #25
        lda (CFG_LO),y          ; engine flags
        ldx $060C
        sta LOG_FLAGS,x
        ldy #28
        lda (CFG_LO),y          ; screen count
        sta LOG_SCREENS,x
        sta $060A
        ; screen data checksum
        lda #0
        sta SUM_LO
        sta SUM_HI
        ldx #0
.slot:
        cpx $060A
        beq .screens_done
        stx $0608
        lda #13
        jsr $C2C5               ; engine bank for the page table
        ldx $0608
        txa
        jsr ENG_SCREEN_PAGE
        bcs .next_slot
        sta $0609               ; page
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a
        clc
        adc #8
        jsr $C2C5               ; screen data bank 8 or 9
        lda $0609
        and #$3F
        clc
        adc #$80
        sta DATA_HI
        lda #0
        sta DATA_LO
        ldy #0
.sum:
        lda (DATA_LO),y
        clc
        adc SUM_LO
        sta SUM_LO
        bcc .carry
        inc SUM_HI
.carry:
        iny
        cpy #240
        bne .sum
.next_slot:
        ldx $0608
        inx
        jmp .slot
.screens_done:
        ldx $060C
        lda SUM_LO
        sta LOG_SUM_LO,x
        lda SUM_HI
        sta LOG_SUM_HI,x
        jmp play

; --- play: satisfy the trigger, then run the engine tick -------------------
play:
        lda #13
        jsr $C2C5
        ldx STEP
        lda TRIGGER0_KIND,x
        cmp #4
        bne .notboss0
        lda STEP
        sta ACT_STATE + 15
        lda #1
        sta ACT_STATE + 13
.notboss0:
        lda TRIGGER1_KIND,x
        cmp #4
        bne .notboss1
        lda STEP
        sta ACT_STATE + 15
        lda #1
        sta ACT_STATE + 13
.notboss1:
        lda SCENARIO
        beq .boundary
        lda TRIGGER1_KIND,x
        cmp #2                  ; door cell?
        beq .door
.boundary:
        ldx STEP
        lda TRIGGER0_KIND,x
        cmp #2
        beq .door0
        ; boundary trigger: camera cell + player pixel threshold
        lda TRIGGER0_CAMERA,x
        sta CAMERA_X
        lda #$FF
        sta PLAYER_X
        jmp .tick
.door0:
        lda TRIGGER0_CAMERA,x
        sta CAMERA_X
        lda TRIGGER0_X,x
        jsr cell_x
        lda TRIGGER0_Y,x
        jsr cell_y
        jmp .tick
.door:
        lda TRIGGER1_CAMERA,x
        sta CAMERA_X
        lda TRIGGER1_X,x
        jsr cell_x
        lda TRIGGER1_Y,x
        jsr cell_y
.tick:
        lda #0
        jsr $C2C5               ; back to bank 0 like the native tick
        jsr fx_tick             ; never returns on a transition
        jmp loader

cell_x:
        asl a
        asl a
        asl a
        asl a
        clc
        adc #8
        sta PLAYER_X
        rts
cell_y:
        asl a
        asl a
        asl a
        asl a
        clc
        adc #8
        sta PLAYER_FOOT_Y
        rts

; --- MMC1 control register (five serial writes) ---------------------------
mmc1_control:
        ldy #5
.loop:
        pha
        and #1
        sta $8000
        pla
        lsr a
        dey
        bne .loop
        rts

; --- native mapper routine contract --------------------------------------
        .org $C2C5
bank_select_native:
        sta BANK_SHADOW
        sta $E000
        lsr a
        sta $E000
        lsr a
        sta $E000
        lsr a
        sta $E000
        lsr a
        sta $E000
        rts

; --- synthetic sound-command observation (no proprietary code) --------------
        .org $CE20
        inc $0750
        sta $0751
        rts

; --- native completion contract ------------------------------------------
        .org $D5D7
complete_native:
        inc STEP
        ldx #$FF
        txs
        jmp loader

; --- vectors --------------------------------------------------------------
        .org $FFFA
        .word reset             ; NMI
        .word reset             ; RESET
        .word reset             ; IRQ
