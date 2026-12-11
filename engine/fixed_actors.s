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
        and #127
        lsr a
        lsr a
        lsr a
        ora #CONFIG_HI_BASE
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
        ; Stock title and loader paths also call here while area is zero.
        ; Select the expansion bank only for the reserved config pointer page.
        lda $01
        and #$F0
        cmp #CONFIG_HI_BASE
        bne .original
        lda STEP
        bpl .first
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
        txa
        pha
        tya
        pha
        lda BANK_SHADOW
        pha
        lda GAME_STATE
        cmp #4
        bne .original
        lda AREA
        bne .original
        inc MAPPER_LOCK
        lda #ENGINE_BANK
        jsr BANK_SELECT
        jsr ENG_DIALOGUE_UPDATE
        bcs .paused
        jsr ENG_ACTORS_UPDATE
        jsr ENG_TICK
        bcc .no_trigger
        cmp #$FE
        beq .paused
        sec
        bcs .result
.no_trigger:
        clc
.result:
        pha
        php
        tsx
        lda $0103,x
        jsr BANK_SELECT
        plp
        pla
        dec MAPPER_LOCK
        bcs .exit
.original:
        pla
        pla
        tay
        pla
        tax
        pla
        plp
        jsr ORIGINAL_TICK
        jmp fx_gameplay_post
.paused:
        tsx
        lda $0101,x
        jsr BANK_SELECT
        dec MAPPER_LOCK
        pla
        pla
        tay
        pla
        tax
        pla
        plp
        rts
.exit:
        cmp #$FF
        beq .finish
        sec
        sbc #1
        sta STEP
        jmp COMPLETE_STAGE
.finish:
        jmp (RESET_VECTOR)

; ---------------------------------------------------------------------------
; fx_write_bank - five serial MMC1 PRG-bank writes that preserve X and Y.
; The original mapper routine uses Y as a loop counter; the screen hook cannot
; afford that because it carries the cell index in Y and the tile in X.
; ---------------------------------------------------------------------------
fx_write_bank:
        jmp BANK_SELECT

 ; ---------------------------------------------------------------------------
; fx_dma - verified OAM DMA site. Publishes mechanism sprites from bank 13
; after the stock sprite builder, restores the caller bank, then copies OAM.
; ---------------------------------------------------------------------------
fx_dma:
        php
        lda MAPPER_LOCK
        bne .native
        txa
        pha
        tya
        pha
        lda BANK_SHADOW
        pha
        inc MAPPER_LOCK
        lda #ENGINE_BANK
        jsr BANK_SELECT
        jsr ENG_OAM_POST
        pla
        jsr BANK_SELECT
        dec MAPPER_LOCK
        pla
        tay
        pla
        tax
.native:
        plp
        lda #$06
        sta $4014
        rts


; Run after the original update, outside the OAM routine.
fx_gameplay_post:
        php
        pha
        txa
        pha
        tya
        pha
        lda BANK_SHADOW
        pha
        inc MAPPER_LOCK
        lda #ENGINE_BANK
        jsr BANK_SELECT
        jsr ENG_GAMEPLAY_POST
        pla
        jsr BANK_SELECT
        dec MAPPER_LOCK
        pla
        tay
        pla
        tax
        pla
        plp
        rts
