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
        pha
        jsr ENG_DIALOGUE_TRIGGER
        bcs .paused_trigger
        pla
        sec
        jmp .result
.paused_trigger:
        pla
        jmp .paused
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
        jmp ORIGINAL_TICK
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

; ---------------------------------------------------------------------------
; fx_screen - replacement for the verified 3-byte screen read site ($CA81).
; Contract of the original site: LDA ($0E),Y ; TAX - returns A=tile, X=tile,
; leaves Y and the caller's PRG bank intact, N/Z from the tile.
; Expansion slots are read from the packed 256-byte pages in banks 8-10; any
; other address keeps the original read through the caller's current bank.
; ---------------------------------------------------------------------------
fx_screen:
        php
        lda ZP_SCREEN_LO
        pha
        lda ZP_SCREEN_HI
        pha
        lda BANK_SHADOW
        pha
        tya
        pha
        inc MAPPER_LOCK
        lda #ENGINE_BANK
        jsr fx_write_bank
        jsr ENG_SCREEN_LOOKUP
        bcs .fallback
        pha                     ; page
        lda #0
        jsr fx_write_bank
        pla                     ; page
        pha
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a
        clc
        adc #8
        jsr fx_write_bank       ; screen data bank 8..10
        pla                     ; page
        and #$3F
        clc
        adc #$80
        sta ZP_SCREEN_HI
        lda #0
        sta ZP_SCREEN_LO
        pla                     ; cell index
        tay
        lda (ZP_SCREEN_LO),y
        tax                     ; X = tile
        pla                     ; caller bank
        jsr fx_write_bank
        dec MAPPER_LOCK
        pla
        sta ZP_SCREEN_HI
        pla
        sta ZP_SCREEN_LO
        plp
        txa
        rts
.fallback:
        pla
        tay                     ; cell index
        pla                     ; caller bank
        jsr fx_write_bank
        dec MAPPER_LOCK
        pla
        sta ZP_SCREEN_HI
        pla
        sta ZP_SCREEN_LO
        plp
        lda (ZP_SCREEN_LO),y
        tax
        rts
