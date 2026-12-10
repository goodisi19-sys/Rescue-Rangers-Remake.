; Native campaign engine - fixed-bank stubs.
;
; The fixed bank ($C000-$FFFF) stays mapped while MMC1 switches the $8000
; window, so every routine that must survive a bank switch lives here.  The
; stubs are compact: the real logic is in the engine bank ($A000, bank 13).
;
; Patch contract (matches the earlier verified PAL probes):
;   $D8BD  6-byte call site -> selector returning A=low, Y=high config pointer
;   $D907  $D9AD  $D9CF  5-byte sites -> config bank select + jmp $C2C5
;   $D17A  3-byte call site -> active gameplay tick wrapper
; All patches are verified against the original bytes before installation.

; ---------------------------------------------------------------------------
; fx_selector - area 0 selects the expansion config; other areas keep the
; original $DA46 route table untouched.
; ---------------------------------------------------------------------------
fx_selector:
        lda AREA
        bne .original
        lda STEP
        cmp #CONFIG_TOTAL
        bcs .original
        lda STEP
        lsr a
        lsr a
        lsr a
        clc
        adc #CONFIG_HI_BASE
        tay
        lda STEP
        and #$07
        asl a
        asl a
        asl a
        asl a
        asl a
        cpy #0
        clc
        rts
.original:
        lda $DA46,x
        ldy $DA47,x
        rts

; ---------------------------------------------------------------------------
; fx_config_bank - select the PRG bank that holds the config bytes.
; Expansion configs live in banks 14/12/11, the original ones in bank 2.
; Tail-jumps to the native mapper routine so its RTS returns to the caller.
; ---------------------------------------------------------------------------
fx_config_bank:
        lda AREA
        bne .original
        lda STEP
        cmp #128
        bcc .first
        lda #12
        bne .select
.first:
        lda #14
.select:
        jmp BANK_SELECT
.original:
        lda #2
        jmp BANK_SELECT

; ---------------------------------------------------------------------------
; fx_tick - active gameplay tick wrapper.  It asks the engine whether the
; player crossed a segment trigger; on a hit it rewinds the native step cursor
; and lets the original completion routine load the target config.  Without a
; hit it falls through to the untouched original tick.
; ---------------------------------------------------------------------------
fx_tick:
        php
        pha
        lda GAME_STATE
        cmp #4
        bne .original
        lda AREA
        bne .original
        ldy BANK_SHADOW
        inc MAPPER_LOCK
        lda #ENGINE_BANK
        jsr BANK_SELECT
        jsr ENG_TICK
        php
        pha
        tya
        jsr BANK_SELECT
        pla
        plp
        dec MAPPER_LOCK
        bcs .exit
.original:
        pla
        plp
        jmp ORIGINAL_TICK
.exit:
        cmp #$FF
        beq .finish
        sec
        sbc #1
        sta STEP
        jmp COMPLETE_STAGE
.finish:
        jmp (RESET_VECTOR)
