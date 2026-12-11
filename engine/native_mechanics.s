; Native PAL adapter, bank 13. The DMA wrapper preserves the original
; copy to $4014. Gameplay updates run before optional sprite allocation.
NATIVE_PLAYER_X = $0314
NATIVE_PLAYER_X_HI = $0320
NATIVE_FOOT_Y = $02FC
PREVIOUS_PLATFORM_X = NATIVE_STATE + 6
PREVIOUS_SURFACE = NATIVE_STATE + 4
CURRENT_SURFACE = NATIVE_STATE + 7
PLATFORM_DX = NATIVE_STATE + 8
PLATFORM_TRACKED = NATIVE_STATE + 9
PLATFORM_STEP = NATIVE_STATE + 5
PREVIOUS_FOOT = NATIVE_STATE + 13

eng_oam_post:
        php
        pha
        txa
        pha
        tya
        pha
        lda GAME_STATE
        cmp #4
        bne .inactive
        lda AREA
        bne .inactive
        jsr native_platform_physics
        lda S_FORCE_X
        beq .damage
        jsr native_push_x
.damage:
        jsr native_hazard_damage
        jsr native_render_mechanisms
        jmp .done
.inactive:
        lda #0
        sta PLATFORM_TRACKED
        sta NATIVE_STATE + 11
.done:
        pla
        tay
        pla
        tax
        pla
        plp
        rts

native_hazard_damage:
        ; Native hazard damage: $03D4 is the stock P1 hit-point byte.
        lda NATIVE_STATE + 11
        beq .hazard
        dec NATIVE_STATE + 11
        jmp .hazard_done
.hazard:
        lda S_RECT_COUNT
        beq .hazard_done
        cmp #4
        bcc .haz_count
        lda #4
.haz_count:
        sta NATIVE_STATE + 2
        lda #0
        sta NATIVE_STATE + 3
.haz_loop:
        ldx NATIVE_STATE + 3
        txa
        asl a
        asl a
        tay
        lda S_RECTS + 2,y
        cmp #3
        bne .haz_next
        lda S_RECTS + 3,y
        cmp #3
        bne .haz_next
        lda $C0
        sec
        sbc S_RECTS + 0,y
        bcc .haz_next
        cmp #17
        bcs .haz_next
        lda $02FC
        sec
        sbc S_RECTS + 1,y
        bcc .haz_next
        cmp #9
        bcs .haz_next
        lda $03D4
        beq .hazard_done
        dec $03D4
        lda #90
        sta NATIVE_STATE + 11
        jmp .hazard_done
.haz_next:
        inc NATIVE_STATE + 3
        lda NATIVE_STATE + 3
        cmp NATIVE_STATE + 2
        bcc .haz_loop
.hazard_done:
        rts

native_render_mechanisms:
        lda S_RECT_COUNT
        beq .done
        asl a
        asl a
        sta NATIVE_STATE + 2
        lda #0
        sta NATIVE_STATE + 3
.next:
        ldy NATIVE_STATE + 3
        lda S_RECTS + 2,y
        cmp #2
        beq .platform
        cmp #3
        bne .advance
        lda S_RECTS + 3,y
        cmp #3
        bne .advance
        jsr native_draw_steam
        jmp .advance
.platform:
        jsr native_draw_platform
.advance:
        lda NATIVE_STATE + 3
        clc
        adc #4
        sta NATIVE_STATE + 3
        cmp NATIVE_STATE + 2
        bcc .next
.done:
        rts

native_draw_platform:
        lda #$80
        sta NATIVE_STATE + 10
        lda #0
        sta NATIVE_STATE + 12
        lda #4
        jmp native_draw_rect

native_draw_steam:
        lda #1
        sta NATIVE_STATE + 12
        lda S_EFFECT
        and #1
        beq .active
        lda #2
        sta NATIVE_STATE + 12
        lda #$9A
        bne .tile
.active:
        lda S_FRAME
        and #2
        beq .cloud0
        lda #$8A
        bne .tile
.cloud0:
        lda #$89
.tile:
        sta NATIVE_STATE + 10
        lda #2

native_draw_rect:
        sta NATIVE_STATE + 14
        jsr native_find_oam_group
        bcc .done
        ldy NATIVE_STATE + 3
        lda S_RECTS + 1,y
        sta NATIVE_STATE + 1
        lda S_RECTS,y
        sta NATIVE_STATE + 0
.sprite:
        lda NATIVE_STATE + 1
        sta $0600,x
        lda NATIVE_STATE + 10
        sta $0601,x
        lda NATIVE_STATE + 12
        sta $0602,x
        lda NATIVE_STATE + 0
        sta $0603,x
        clc
        adc #8
        sta NATIVE_STATE + 0
        inx
        inx
        inx
        inx
        dec NATIVE_STATE + 14
        bne .sprite
.done:
        rts

; Inspect only the current native OAM buffer. Never erase an occupied sprite
; based on an allocation from a previous frame. Four entries per group.
native_find_oam_group:
        ldx #0
.try:
        stx NATIVE_STATE + 15
        ldy #4
.check:
        lda $0600,x
        cmp #$F0
        bcc .next_group
        inx
        inx
        inx
        inx
        dey
        bne .check
        ldx NATIVE_STATE + 15
        sec
        rts
.next_group:
        lda NATIVE_STATE + 15
        clc
        adc #16
        tax
        bcc .try
        clc
        rts

; For a tracked platform, detect contact against the previous surface and
; snap to the current one. This handles either axis without pulling a
; jumping player back down. Fresh contact must be within the landing band.
native_platform_physics:
        lda S_RECT_COUNT
        beq .missing
        lda S_RECTS + 2
        cmp #2
        bne .missing
        lda S_RECTS + 1
        sec
        sbc #8
        sta CURRENT_SURFACE
        jsr native_platform_contact
        bcc .sample
        jsr native_platform_support
.sample:
        lda #1
        sta PLATFORM_TRACKED
        lda STEP
        sta PLATFORM_STEP
        lda S_RECTS
        sta PREVIOUS_PLATFORM_X
        lda CURRENT_SURFACE
        sta PREVIOUS_SURFACE
        lda NATIVE_FOOT_Y
        sta PREVIOUS_FOOT
        rts
.missing:
        lda #0
        sta PLATFORM_TRACKED
        rts

native_platform_contact:
        lda PLATFORM_TRACKED
        beq .miss
        lda STEP
        cmp PLATFORM_STEP
        bne .miss
        lda NATIVE_PLAYER_X
        sec
        sbc PREVIOUS_PLATFORM_X
        bcc .miss
        cmp #32
        bcs .miss
        lda NATIVE_FOOT_Y
        cmp PREVIOUS_FOOT
        bcc .miss
        sec
        sbc PREVIOUS_SURFACE
        bcc .miss
        cmp #9
        bcs .miss
        sec
        rts
.miss:
        clc
        rts

native_platform_support:
        lda PREVIOUS_FOOT
        cmp PREVIOUS_SURFACE
        bne .settle
        lda $3C                 ; P1 newly pressed buttons
        and #1                  ; A
        beq .settle
        ; Stock bank-2 jump initialization at $AB82.
        lda #$92
        sta $035C
        lda #$08
        sta $B8
        lda #$14
        sta $C6
        rts
.settle:
        jsr native_carry_x
        lda CURRENT_SURFACE
        sta NATIVE_FOOT_Y
        lda #0
        sta $035C
        rts

native_carry_x:
        lda S_RECTS
        sec
        sbc PREVIOUS_PLATFORM_X
native_push_x:
        sta PLATFORM_DX
        bmi .left
        lda #0
        beq .apply
.left:
        lda #$FF
.apply:
        tay
        lda NATIVE_PLAYER_X
        clc
        adc PLATFORM_DX
        sta NATIVE_PLAYER_X
        tya
        adc NATIVE_PLAYER_X_HI
        sta NATIVE_PLAYER_X_HI
        rts
