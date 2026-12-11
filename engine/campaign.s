; Native campaign engine - bank 13 code.
;
; Runs with the engine bank mapped at $8000-$BFFF.  Reads only documented game
; variables and the generated tables, keeps no private RAM and never rewrites
; the original campaign path.
;
; Documented variables (verified by the earlier PAL probes):
;   $40  game state (4 = active gameplay)      $72  area (0 = expansion)
;   $73  step cursor                            $13  camera X cell 0..7
;   $C0  player X (screen pixels)               $C2  player foot Y
;
; Generated tables: $8000 stage, $8100-$8AFF triggers, $8B00 screen pages.

; ---------------------------------------------------------------------------
; eng_tick - decide whether the player leaves the current segment.
; Output: C=1 with A=target step ($FF means campaign finish), C=0 otherwise.
; ---------------------------------------------------------------------------
eng_tick:
        lda STEP
        cmp #CONFIG_TOTAL
        bcs .none
        jsr .first
        bcs .hit
        jsr .rest
        bcs .hit
.none:
        clc
        rts
.hit:
        cmp #$FF
        bne .return_hit
        ; The engine warm-restarts at the end. Volatile WRAM survives that
        ; jump, so reset only the two contiguous private state reservations.
        lda #0
        ldx #CAMPAIGN_WRAM_SIZE - 1
.clear_wram:
        sta ACT_STATE,x
        dex
        cpx #$FF
        bne .clear_wram
        lda #$FF
.return_hit:
        sec
        rts

.first:
        ldx STEP
        lda TRIGGER0_KIND,x
        beq .miss0
        cmp #KIND_FINISH
        beq .finish0
        cmp #KIND_CELL
        beq .cell0
        cmp #KIND_BOSS_EXIT
        beq .boss0
        lda CAMERA_X
        cmp TRIGGER0_CAMERA,x
        bne .miss0
        lda PLAYER_X
        cmp TRIGGER0_Y,x
        bcc .miss0
        lda TRIGGER0_TARGET,x
        sec
        rts
.miss0:
        clc
        rts
.finish0:
        lda #$FF
        sec
        rts
.boss0:
        lda CAMERA_X
        cmp TRIGGER0_CAMERA,x
        bne .miss0
        lda PLAYER_X
        cmp TRIGGER0_Y,x
        bcc .miss0
        lda ACT_STATE + 13
        beq .miss0
        lda TRIGGER0_TARGET,x
        sec
        rts
.cell0:
        lda CAMERA_X
        cmp TRIGGER0_CAMERA,x
        bne .miss0
        lda PLAYER_X
        lsr a
        lsr a
        lsr a
        lsr a
        cmp TRIGGER0_X,x
        bne .miss0
        lda PLAYER_FOOT_Y
        lsr a
        lsr a
        lsr a
        lsr a
        cmp TRIGGER0_Y,x
        bne .miss0
        lda TRIGGER0_TARGET,x
        sec
        rts

.rest:
        ldx STEP
        lda TRIGGER1_KIND,x
        beq .miss1
        cmp #KIND_FINISH
        beq .finish1
        cmp #KIND_CELL
        beq .cell1
        cmp #KIND_BOSS_EXIT
        beq .boss1
        lda CAMERA_X
        cmp TRIGGER1_CAMERA,x
        bne .miss1
        lda PLAYER_X
        cmp TRIGGER1_Y,x
        bcc .miss1
        lda TRIGGER1_TARGET,x
        sec
        rts
.miss1:
        clc
        rts
.finish1:
        lda #$FF
        sec
        rts
.boss1:
        lda CAMERA_X
        cmp TRIGGER1_CAMERA,x
        bne .miss1
        lda PLAYER_X
        cmp TRIGGER1_Y,x
        bcc .miss1
        lda ACT_STATE + 13
        beq .miss1
        lda TRIGGER1_TARGET,x
        sec
        rts
.cell1:
        lda CAMERA_X
        cmp TRIGGER1_CAMERA,x
        bne .miss1
        lda PLAYER_X
        lsr a
        lsr a
        lsr a
        lsr a
        cmp TRIGGER1_X,x
        bne .miss1
        lda PLAYER_FOOT_Y
        lsr a
        lsr a
        lsr a
        lsr a
        cmp TRIGGER1_Y,x
        bne .miss1
        lda TRIGGER1_TARGET,x
        sec
        rts

; ---------------------------------------------------------------------------
; eng_screen_page - map an engine screen slot to its physical 256-byte page.
; Input:  A = slot 0..7, STEP = current step (0..255)
; Output: A = page 0..191 with C=0; C=1 when the slot is not used.
; The page table spans eight 256-byte pages because the route cursor is eight
; bits wide: index = (step & 31) * 8 + slot, table page = step >> 5.
; ---------------------------------------------------------------------------
eng_screen_page:
        cmp #8
        bcs .bad
        pha                     ; slot
        lda STEP
        cmp #CONFIG_TOTAL
        bcs .bad_stack
        lda STEP
        lsr a
        lsr a
        lsr a
        lsr a
        lsr a
        pha                     ; table page 0..7
        lda STEP
        and #31
        asl a
        asl a
        asl a
        tsx
        clc
        adc $0102,x             ; + slot
        tay                     ; index inside the table page
        tsx
        lda $0101,x
        tax                     ; table page
        pla
        pla
        cpx #1
        bcs .pg1
        lda $8B00,y
        clc
        rts
.pg1:
        cpx #2
        bcs .pg2
        lda $8C00,y
        clc
        rts
.pg2:
        cpx #3
        bcs .pg3
        lda $8D00,y
        clc
        rts
.pg3:
        cpx #4
        bcs .pg4
        lda $8E00,y
        clc
        rts
.pg4:
        cpx #5
        bcs .pg5
        lda $8F00,y
        clc
        rts
.pg5:
        cpx #6
        bcs .pg6
        lda $9000,y
        clc
        rts
.pg6:
        cpx #7
        bcs .pg7
        lda $9100,y
        clc
        rts
.pg7:
        lda $9200,y
        clc
        rts
.bad_stack:
        pla
.bad:
        lda #$FF
        sec
        rts

; ---------------------------------------------------------------------------
; eng_screen_slot - decode the native screen-read address into a slot.
; Input:  $0E/$0F = virtual screen address
; Output: A = slot 0..7 with C=0; C=1 when it is not an engine screen.
; ---------------------------------------------------------------------------
eng_screen_slot:
        ldx #7
.loop:
        lda SLOT_ADDRESS_LO,x
        cmp ZP_SCREEN_LO
        bne .next
        lda SLOT_ADDRESS_HI,x
        cmp ZP_SCREEN_HI
        bne .next
        txa
        clc
        rts
.next:
        dex
        bpl .loop
        lda #$FF
        sec
        rts

SLOT_ADDRESS_LO:
        .byte SLOT0 & $FF, SLOT1 & $FF, SLOT2 & $FF, SLOT3 & $FF
        .byte SLOT4 & $FF, SLOT5 & $FF, SLOT6 & $FF, SLOT7 & $FF
SLOT_ADDRESS_HI:
        .byte SLOT0 >> 8, SLOT1 >> 8, SLOT2 >> 8, SLOT3 >> 8
        .byte SLOT4 >> 8, SLOT5 >> 8, SLOT6 >> 8, SLOT7 >> 8

; ---------------------------------------------------------------------------
; eng_stage_of - stage index that owns the current step.
; Output: A = stage index with C=0; C=1 when the step is outside.
; ---------------------------------------------------------------------------
eng_stage_of:
        ldy #0
.loop:
        tya
        asl a
        asl a
        asl a
        tax
        lda STAGE_TABLE,x
        cmp STEP
        beq .found
        bcs .previous
        iny
        cpy #STAGE_COUNT
        bcc .loop
.previous:
        dey
        bmi .none
.found:
        tya
        clc
        rts
.none:
        lda #$FF
        sec
        rts

; ---------------------------------------------------------------------------
; eng_screen_lookup - resolve $0E/$0F to a packed screen page.
; Output: A = page 0..191 with C=0; C=1 when the address is not an engine slot.
; ---------------------------------------------------------------------------
eng_screen_lookup:
        jsr eng_screen_slot
        bcs .none
        jsr eng_screen_page
        bcs .none
        clc
        rts
.none:
        sec
        rts
