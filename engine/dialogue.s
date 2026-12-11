; Russian dialogue runtime - engine bank 13.
;
; Data shares the engine bank, so reading a scene never switches PRG:
;   DIALOG_PAYLOAD  scene records: row count, then [length][tile...] per row
;   DIALOG_EVENTS   count + 8-byte event records
;   DIALOG_STORY    count + 8-byte story records (kind, stage, scene, music, pad...)
;   DIALOG_BOSS     one story-flag byte per stage (0xFF = none)
;
; A scene is a text overlay: the runtime pauses gameplay (dlg_update returns
; carry set), disables rendering only while writing VRAM/CHR/palette, selects
; the font CHR bank, draws up to four rows of Cyrillic tiles, waits for A/START
; and restores PPU, CHR and the game's zero-page screen pointer on completion.

; --- state block ($6040-$607F) --------------------------------------------
D_MAGIC0   = DLG_STATE + 0
D_MAGIC1   = DLG_STATE + 1
D_FLAGS    = DLG_STATE + 2
D_SEEN     = DLG_STATE + 3
D_ACTIVE   = DLG_STATE + 5
D_SCENE    = DLG_STATE + 6
D_OFF      = DLG_STATE + 7
D_LEN      = DLG_STATE + 9
D_ROWS     = DLG_STATE + 11
D_CUR      = DLG_STATE + 12
D_SET      = DLG_STATE + 14
D_STATUS   = DLG_STATE + 15
D_LASTSTEP = DLG_STATE + 16
D_BOSSST   = DLG_STATE + 17
D_STAGE    = DLG_STATE + 18
D_PAGE     = DLG_STATE + 19
D_DELAY    = DLG_STATE + 20
D_LASTBTN  = DLG_STATE + 21
D_BTN      = DLG_STATE + 22
D_BOOT     = DLG_STATE + 23
D_ENTRY    = DLG_STATE + 24
D_PPU      = DLG_STATE + 25
D_PAL      = DLG_STATE + 26
D_TMP0     = DLG_STATE + 34
D_TMP1     = DLG_STATE + 35
D_TMP2     = DLG_STATE + 36
D_TMP3     = DLG_STATE + 37
D_SAVE0E   = DLG_STATE + 38
D_SAVE0F   = DLG_STATE + 39
D_LINE     = DLG_STATE + 40
D_END      = DLG_STATE + 41
D_PEND     = DLG_STATE + 43
D_TARGET   = DLG_STATE + 44
D_AUDIO_PREV = DLG_STATE + 45

; --- init ------------------------------------------------------------------
dlg_init:
        lda D_MAGIC0
        cmp #$52
        bne .make
        lda D_MAGIC1
        cmp #$55
        beq .ready
.make:
        lda #$52
        sta D_MAGIC0
        lda #$55
        sta D_MAGIC1
        lda #0
        sta D_FLAGS
        sta D_SEEN
        sta D_SEEN + 1
        sta D_ACTIVE
        sta D_STATUS
        sta D_SCENE
        sta D_SET
        sta D_BOSSST
        sta D_PAGE
        sta D_DELAY
        sta D_LASTBTN
        sta D_BOOT
        sta D_ENTRY
        lda #$FF
        sta D_LASTSTEP
        lda #1
        sta D_BOOT
        lda #0
        sta D_ENTRY
.ready:
        clc
        rts

; ---------------------------------------------------------------------------
; dlg_update - one frame; C=1 while a scene is active (gameplay paused).
; ---------------------------------------------------------------------------
dlg_update:
        jsr dlg_init
        lda ZP_SCREEN_LO
        sta D_SAVE0E
        lda ZP_SCREEN_HI
        sta D_SAVE0F
        lda D_ACTIVE
        beq .idle
        jsr dlg_frame
        jmp .finish
.idle:
        jsr dlg_stage
.finish:
        lda D_SAVE0E
        sta ZP_SCREEN_LO
        lda D_SAVE0F
        sta ZP_SCREEN_HI
        lda D_ACTIVE
        bne .active_pause
        lda D_PEND
        beq .resumed
        lda #0
        sta D_PEND
        lda D_TARGET
        sec
        sbc #1
        sta STEP
        jmp COMPLETE_STAGE
.active_pause:
        sec
        rts
.resumed:
        clc
        rts

; stage entry, boot scene and boss victory dispatch
dlg_stage:
        jsr eng_stage_of
        bcs .done
        sta D_STAGE
        lda D_LASTSTEP
        cmp STEP
        beq .same
        lda STEP
        sta D_LASTSTEP
        lda #0
        sta D_ENTRY
.same:
        ; boot scene once per session
        lda D_BOOT
        beq .entry
        lda #0
        sta D_BOOT
        lda #0
        jsr dlg_try
        lda D_ACTIVE
        bne .done
.entry:
        lda D_ENTRY
        bne .boss
        lda #1
        sta D_ENTRY
        jsr dlg_try
        lda D_ACTIVE
        bne .done
.boss:
        lda ACT_STATE + 13
        beq .done
        lda D_BOSSST
        cmp D_STAGE
        beq .done
        lda D_STAGE
        sta D_BOSSST
        ldx D_STAGE
        lda DIALOG_BOSS,x
        cmp #$FF
        beq .nofalg
        ora D_FLAGS
        sta D_FLAGS
.nofalg:
        lda #2
        jsr dlg_try
.done:
        rts

; A = trigger kind; start the first unseen scene whose requirements are met
dlg_try:
        sta D_TMP0
        lda DIALOG_STORY
        cmp #17
        bcc .count_ok
        lda #0
.count_ok:
        asl a
        asl a
        asl a
        sta D_TMP1
        ldx #0
.loop:
        cpx D_TMP1
        bcs .none
        lda DIALOG_STORY + 1,x
        cmp D_TMP0
        bne .next
        cmp #0
        beq .kind_ok
        lda DIALOG_STORY + 2,x
        cmp D_STAGE
        bne .next
.kind_ok:
        stx D_TMP3
        lda DIALOG_STORY + 3,x
        sta D_SCENE
        jsr dlg_seen_bit
        ldx D_TMP3
        bcs .next
        lda DIALOG_EVENTS + 6,x
        and D_FLAGS
        cmp DIALOG_EVENTS + 6,x
        bne .next
        lda DIALOG_EVENTS + 2,x
        sta D_OFF
        lda DIALOG_EVENTS + 3,x
        sta D_OFF + 1
        lda DIALOG_EVENTS + 4,x
        sta D_LEN
        lda DIALOG_EVENTS + 5,x
        sta D_LEN + 1
        lda DIALOG_EVENTS + 7,x
        sta D_SET
        lda DIALOG_STORY + 4,x ; cue byte in the selected record, zero = retain
        jsr dlg_begin
        rts
.next:
        inx
        inx
        inx
        inx
        inx
        inx
        inx
        inx
        jmp .loop
.none:
        rts

; C=1 when D_SCENE is in the seen bitset
dlg_seen_bit:
        lda D_SCENE
        lsr a
        lsr a
        lsr a
        tax
        lda D_SCENE
        and #7
        tay
        lda D_SEEN,x
        cpy #0
        beq .test
.shift:
        lsr a
        dey
        bne .shift
.test:
        and #1
        beq .unseen
        sec
        rts
.unseen:
        clc
        rts

; ---------------------------------------------------------------------------
; dlg_before_transition - play a stage-exit scene before the next level.
; A = target step; C=1 when a scene started and the transition is pending.
; ---------------------------------------------------------------------------
dlg_before_transition:
        cmp #$FF
        beq .none
        sta D_TARGET
        jsr eng_stage_of
        bcs .none
        sta D_STAGE
        clc
        adc #1
        asl a
        asl a
        asl a
        tax
        lda STAGE_TABLE,x
        cmp D_TARGET
        bne .none
        lda #3
        jsr dlg_try
        lda D_ACTIVE
        beq .none
        lda #1
        sta D_PEND
        sec
        rts
.none:
        clc
        rts

; ---------------------------------------------------------------------------
; begin a scene: read rows, save PPU, select CHR, render page 0
; ---------------------------------------------------------------------------
dlg_begin:
        jsr dlg_audio_begin
        lda #1
        sta D_ACTIVE
        lda #0
        sta D_PAGE
        sta D_LINE
        lda #20
        sta D_DELAY
        sta D_LASTBTN
        lda D_OFF
        sta D_CUR
        lda D_OFF + 1
        sta D_CUR + 1
        jsr dlg_next_byte
        sta D_ROWS
        lda D_OFF
        clc
        adc D_LEN
        sta D_END
        lda D_OFF + 1
        adc D_LEN + 1
        sta D_END + 1
        lda $2001
        sta D_PPU
        jsr dlg_render_page
        rts

; A = verified native scene cue; zero keeps the current stage music.
; Only the opening restores the previous stage cue. Victory and ending
; themes are left to the native next-stage/reset flow, never retriggered per page.
dlg_audio_begin:
        ldx #0
        stx D_AUDIO_PREV
        cmp #0
        beq .done
        cmp #$0F
        bne .play
        ldx $B6
        stx D_AUDIO_PREV
.play:
        jsr STOCK_SOUND_COMMAND
.done:
        rts

; render the current page with rendering disabled
dlg_render_page:
        lda #0
        sta $2001
        jsr dlg_pal_save
        jsr dlg_pal_set
        lda #DLG_CHR_WRITE
        jsr dlg_chr_write
        jsr dlg_clear_rows
        lda D_OFF
        clc
        adc #1
        sta D_CUR
        lda D_OFF + 1
        adc #0
        sta D_CUR + 1
        lda D_PAGE
        asl a
        asl a
        sta D_TMP1
.skip:
        lda D_TMP1
        beq .draw
        jsr dlg_skip_row
        dec D_TMP1
        jmp .skip
.draw:
        lda #0
        sta D_LINE
.line:
        lda D_LINE
        cmp #4
        bcs .done
        ; stop when the cursor reached the scene end
        lda D_CUR + 1
        cmp D_END + 1
        bcc .row
        bne .done
        lda D_CUR
        cmp D_END
        bcc .row
        jmp .done
.row:
        jsr dlg_draw_row
        inc D_LINE
        jmp .line
.done:
        lda D_PPU
        ora #$18
        sta $2001
        rts

; read the next payload byte at D_CUR and advance
dlg_next_byte:
        lda D_CUR
        clc
        adc #<DIALOG_PAYLOAD
        sta ZP_SCREEN_LO
        lda D_CUR + 1
        adc #>DIALOG_PAYLOAD
        sta ZP_SCREEN_HI
        ldy #0
        lda (ZP_SCREEN_LO),y
        inc D_CUR
        bne .done
        inc D_CUR + 1
.done:
        rts

dlg_skip_row:
        jsr dlg_next_byte
        sta D_TMP0
.skip:
        lda D_TMP0
        beq .done
        jsr dlg_next_byte
        dec D_TMP0
        jmp .skip
.done:
        rts

; draw one row at $2000 + (9 + line*2)*32 + 3
dlg_draw_row:
        jsr dlg_next_byte
        sta D_TMP0
        beq .done
        lda D_LINE
        asl a
        clc
        adc #9
        sta D_TMP1
        lda #0
        sta D_TMP2
        lda D_TMP1
        asl a
        rol D_TMP2
        asl a
        rol D_TMP2
        asl a
        rol D_TMP2
        asl a
        rol D_TMP2
        asl a
        rol D_TMP2
        clc
        adc #3
        sta D_TMP1
        lda D_TMP2
        adc #$20
        sta D_TMP2
        lda D_TMP2
        ldx D_TMP1
        sta $2006
        stx $2006
.tiles:
        jsr dlg_next_byte
        sta $2007
        dec D_TMP0
        bne .tiles
.done:
        rts

; clear 256 nametable bytes from $2100 with tile 0
dlg_clear_rows:
        lda #$21
        ldx #$00
        sta $2006
        stx $2006
        lda #0
        ldx #0
.loop:
        sta $2007
        inx
        bne .loop
        rts

; palette: save/restore entry 0 and 1 of the four background palettes
dlg_pal_save:
        ldx #0
.loop:
        lda dlg_pal_addr,x
        sta $2006
        lda dlg_pal_addr + 1,x
        sta $2006
        lda $2007
        lda $2007
        sta D_PAL,x
        inx
        inx
        cpx #8
        bcc .loop
        rts

dlg_pal_set:
        ldx #0
.loop:
        lda dlg_pal_addr,x
        sta $2006
        lda dlg_pal_addr + 1,x
        sta $2006
        txa
        and #1
        beq .black
        lda #$30
        bne .write
.black:
        lda #$0F
.write:
        sta $2007
        inx
        cpx #8
        bcc .loop
        rts

dlg_pal_restore:
        ldx #0
.loop:
        lda dlg_pal_addr,x
        sta $2006
        lda dlg_pal_addr + 1,x
        sta $2006
        lda D_PAL,x
        sta $2007
        inx
        cpx #8
        bcc .loop
        rts

dlg_pal_addr:
        .byte $3F, $00, $3F, $01, $3F, $05, $3F, $06
        .byte $3F, $09, $3F, $0A, $3F, $0D, $3F, $0E

; MMC1 CHR0 register, five serial writes to $A000
dlg_chr_write:
        sta $A000
        lsr a
        sta $A000
        lsr a
        sta $A000
        lsr a
        sta $A000
        lsr a
        sta $A000
        rts

; ---------------------------------------------------------------------------
; active scene frame: input, debounce, page advance, completion
; ---------------------------------------------------------------------------
dlg_frame:
        lda D_DELAY
        beq .input
        dec D_DELAY
        rts
.input:
        jsr dlg_buttons
        sta D_BTN
        and D_LASTBTN
        bne .held
        lda D_BTN
        and #$09
        beq .held
        ; Native menu confirmation, accepted button edge only.
        lda #$32
        jsr STOCK_SFX_COMMAND
        jsr dlg_advance
.held:
        lda D_BTN
        sta D_LASTBTN
        rts

dlg_buttons:
        lda #1
        sta $4016
        lda #0
        sta $4016
        lda $4016
        and #1
        sta D_TMP0
        lda $4016
        lda $4016
        lda $4016
        and #1
        asl a
        asl a
        asl a
        ora D_TMP0
        rts

dlg_advance:
        inc D_PAGE
        lda D_PAGE
        asl a
        asl a
        cmp D_ROWS
        bcs .done
        lda #12
        sta D_DELAY
        jsr dlg_render_page
        rts
.done:
        jsr dlg_complete
        rts

dlg_complete:
        lda D_FLAGS
        ora D_SET
        sta D_FLAGS
        lda D_SCENE
        lsr a
        lsr a
        lsr a
        tax
        lda D_SCENE
        and #7
        tay
        lda #1
        cpy #0
        beq .store
.shift:
        asl a
        dey
        bne .shift
.store:
        ora D_SEEN,x
        sta D_SEEN,x
        lda #0
        sta D_ACTIVE
        lda #1
        sta D_STATUS
        jsr dlg_pal_restore
        lda #DLG_CHR_RESTORE
        jsr dlg_chr_write
        lda D_PPU
        sta $2001
        lda D_AUDIO_PREV
        beq .done
        pha
        lda #0
        sta D_AUDIO_PREV
        pla
        jsr STOCK_SOUND_COMMAND
.done:
        rts
