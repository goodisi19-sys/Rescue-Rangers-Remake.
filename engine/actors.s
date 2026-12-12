; Native actor, boss and mechanism runtime - bank 13.
;
; Table driven: actor_pack emits a per-stage actor index, a 12-byte actor pool
; and a boss phase table.  The runtime keeps one guarded state block in RAM
; (ACT_STATE) and publishes a compact report for the native adapter:
;
;   S_EXIT      1 when the boss is defeated and the exit is open
;   S_HIT       bit0 player was hit this frame, bit7 player died
;   S_FORCE_X/Y signed push for conveyor/crane/wind (adapter applies)
;   S_RECTS     up to four 4-byte rects (x, y, type, size); type 1 solid,
;               2 platform, 3 hazard.  Sizes: 0 16x16, 1 32x8, 2 32x24,
;               3 16x24, 4 32x32.  The adapter feeds them to native collision
;               and sprite code; this runtime never edits the metatile map.
;   S_WATER     current rising-water level (0 when inactive)
;
; Boss damage input: the adapter sets S_INPUT_HIT=1 when a thrown native object
; hits the boss; the runtime consumes it only during a vulnerable window.

; --- state block -----------------------------------------------------------
S_MAGIC0      = ACT_STATE + 0
S_MAGIC1      = ACT_STATE + 1
S_FRAME       = ACT_STATE + 2
S_HP          = ACT_STATE + 4
S_IFRAME      = ACT_STATE + 5
S_HIT         = ACT_STATE + 6
S_EFFECT      = ACT_STATE + 7
S_BOSS_HP     = ACT_STATE + 8
S_BOSS_PHASE  = ACT_STATE + 9
S_BOSS_TIMER  = ACT_STATE + 10
S_BOSS_STATE  = ACT_STATE + 11
S_BOSS_FLAGS  = ACT_STATE + 12
S_EXIT        = ACT_STATE + 13
S_AMMO        = ACT_STATE + 14
S_INIT_STEP   = ACT_STATE + 15
S_INPUT_HIT   = ACT_STATE + 16
S_FORCE_X     = ACT_STATE + 17
S_FORCE_Y     = ACT_STATE + 18
S_RECT_COUNT  = ACT_STATE + 19
S_RECTS       = ACT_STATE + 20
S_LAST_STATE  = ACT_STATE + 36
S_BOSS_IHIT   = ACT_STATE + 37
S_STAGE       = ACT_STATE + 38
S_ACTOR_OFF   = ACT_STATE + 39
S_ACTOR_CNT   = ACT_STATE + 41
S_ACTOR_X     = ACT_STATE + 42
S_P0          = ACT_STATE + 44
S_P1          = ACT_STATE + 45
S_P2          = ACT_STATE + 46
S_TMP0        = ACT_STATE + 47
S_TMP1        = ACT_STATE + 48
S_TMP2        = ACT_STATE + 49
S_WATER       = ACT_STATE + 50
S_BX          = ACT_STATE + 51
S_BY          = ACT_STATE + 52
S_BMAXHP      = ACT_STATE + 53
S_BOSS_ID     = ACT_STATE + 54
S_BBASE_X     = ACT_STATE + 55
S_BBASE_Y     = ACT_STATE + 56
S_LOOP        = ACT_STATE + 57
S_ROW         = ACT_STATE + 58
S_AUDIO_NOW   = ACT_STATE + 59
S_AUDIO_PREV  = ACT_STATE + 60
S_AUDIO_EDGE  = ACT_STATE + 61
S_AUDIO_DELAY = ACT_STATE + 62

BOSS_ACTIVE   = $01
BOSS_VULN     = $02
BOSS_CLEARED  = $04
BOSS_MUSIC_STARTED = $08
STOCK_SOUND_COMMAND = $CE20
STOCK_SFX_COMMAND = $CE31
; Observed native enemy-contact reaction on exact Europe PAL cartridge.
STOCK_SFX_PLAYER_HIT = $25
; Native crate collision with enemy, verified by real PAL differential replay.
STOCK_SFX_ENEMY_HIT = $2D
; Original action sounds reused as authored mechanism cues, not stock mechanism IDs.
STOCK_SFX_SWISH = $24
STOCK_SFX_SWITCH = $32
STOCK_SFX_CLANK = $2D
MECH_SWISH = 1
MECH_SWITCH = 2
MECH_CLANK = 4
; Indexed by actor_pack.BOSSES (0=none, 1=mole, 2=mepps, 3=robo_cat, 4=fat_cat).
BOSS_FIGHT_CUES: .byte 0, $1E, $1E, $0E, $1F

RECT_SOLID    = 1
RECT_PLATFORM = 2
RECT_HAZARD   = 3

STATE_INTRO   = 1
STATE_ATTACK  = 2
STATE_VULN    = 3
STATE_CLEARED = 5

SIZE_W: .byte 16, 32, 32, 16, 32
SIZE_H: .byte 16, 8, 24, 24, 32

; ---------------------------------------------------------------------------
; eng_actors_init - create the guarded state block once.
; ---------------------------------------------------------------------------
eng_actors_init:
        lda S_MAGIC0
        cmp #$44
        bne .make
        lda S_MAGIC1
        cmp #$53
        beq .ready
.make:
        lda #$44
        sta S_MAGIC0
        lda #$53
        sta S_MAGIC1
        lda #0
        ldx #S_AUDIO_DELAY - S_FRAME
.clear:
        sta S_FRAME,x
        dex
        bpl .clear
        lda #$FF
        sta S_INIT_STEP
        lda #3
        sta S_HP
        lda #6
        sta S_AMMO
.ready:
        clc
        rts

; ---------------------------------------------------------------------------
; eng_actors_segment - reset per-segment encounter state.
; ---------------------------------------------------------------------------
eng_actors_segment:
        jsr eng_actors_init
        lda STEP
        cmp S_INIT_STEP
        bne .new_segment
        rts
.new_segment:
        sta S_INIT_STEP
        lda #0
        sta S_EXIT
        sta S_FORCE_X
        sta S_FORCE_Y
        sta S_RECT_COUNT
        sta S_BOSS_FLAGS
        sta S_BOSS_TIMER
        sta S_BOSS_STATE
        sta S_BOSS_HP
        sta S_BOSS_ID
        sta S_BOSS_IHIT
        sta S_AUDIO_PREV
        sta S_AUDIO_DELAY
        sta S_WATER
        sta S_FRAME
        sta S_FRAME + 1
        lda #1
        sta S_BOSS_PHASE
        jsr eng_stage_of
        sta S_STAGE
        bcs .done
        ; activate only in the stage's boss segment (stage table byte 3)
        asl a
        asl a
        asl a
        tay
        lda STAGE_TABLE + 3,y
        cmp STEP
        bne .done
        lda S_STAGE
        asl a
        asl a
        tay
        lda ACT_TABLE + 3,y
        beq .done
        sta S_BOSS_ID
        tax
        txa
        asl a
        asl a
        asl a
        asl a
        asl a
        tay
        lda ACT_BOSS + 0,y
        sta S_BOSS_HP
        sta S_BMAXHP
        lda #BOSS_ACTIVE
        sta S_BOSS_FLAGS
        lda #STATE_INTRO
        sta S_BOSS_STATE
        lda #45
        sta S_BOSS_TIMER
        ; Segment setup precedes the usual per-frame ROW_TABLE refresh.
        ; Resolve the new screen row *before* finding the boss actor.
        ldx STEP
        lda ROW_TABLE,x
        sta S_ROW
        jsr eng_boss_find
        ; Exactly once at boss segment activation; native dispatcher owns APU.
        lda #$0D
        jsr STOCK_SOUND_COMMAND
.done:
        rts

; Read field Y from the full 16-bit actor offset. No new RAM or ZP.
act_read:
        tya
        clc
        adc S_ACTOR_X
        tax
        lda S_ACTOR_X + 1
        adc #0
        beq .p0
        cmp #1
        beq .p1
        cmp #2
        beq .p2
        cmp #3
        beq .p3
        cmp #4
        beq .p4
        cmp #5
        beq .p5
        cmp #6
        beq .p6
        lda #$FF
        rts
.p0:
        lda ACT_POOL,x
        rts
.p1:
        lda ACT_POOL + $100,x
        rts
.p2:
        lda ACT_POOL + $200,x
        rts
.p3:
        lda ACT_POOL + $300,x
        rts
.p4:
        lda ACT_POOL + $400,x
        rts
.p5:
        lda ACT_POOL + $500,x
        rts
.p6:
        lda ACT_POOL + $600,x
        rts

; find the boss actor (type 2) and copy its position to the base and live vars
eng_boss_find:
        lda S_STAGE
        asl a
        asl a
        tay
        lda ACT_TABLE + 2,y
        sta S_ACTOR_CNT
        lda ACT_TABLE + 0,y
        sta S_ACTOR_X
        lda ACT_TABLE + 1,y
        sta S_ACTOR_X + 1
        lda #0
        sta S_LOOP
.loop:
        ldx S_ACTOR_X
        ldy #10
        jsr act_read
        cmp S_ROW
        bne .skip
        ldy #0
        jsr act_read
        cmp #2
        beq .found
.skip:
        lda S_ACTOR_X
        clc
        adc #ACTOR_RECORD
        sta S_ACTOR_X
        bcc .offset_ok
        inc S_ACTOR_X + 1
.offset_ok:
        inc S_LOOP
        lda S_LOOP
        cmp S_ACTOR_CNT
        bcc .loop
        rts
.found:
        ldy #2
        jsr act_read
        sta S_BBASE_X
        sta S_BX
        ldy #3
        jsr act_read
        sta S_BBASE_Y
        sta S_BY
        rts

; ---------------------------------------------------------------------------
; eng_actors_update - one frame of mechanism and boss simulation.
; ---------------------------------------------------------------------------
eng_actors_update:
        jsr eng_actors_init
        jsr eng_actors_segment
        inc S_FRAME
        bne .frame_ok
        inc S_FRAME + 1
.frame_ok:
        lda #0
        sta S_HIT
        sta S_FORCE_X
        sta S_FORCE_Y
        sta S_EFFECT
        sta S_RECT_COUNT
        sta S_AUDIO_NOW
        lda S_AUDIO_DELAY
        beq .audio_ready
        dec S_AUDIO_DELAY
.audio_ready:
        lda S_IFRAME
        beq .no_iframe
        dec S_IFRAME
.no_iframe:
        lda S_BOSS_IHIT
        beq .no_bihit
        dec S_BOSS_IHIT
.no_bihit:
        ldx STEP
        lda ROW_TABLE,x
        sta S_ROW
        jsr eng_actors_walk
        jsr eng_boss_update
        jsr eng_boss_attack
        lda S_AUDIO_PREV
        eor #$FF
        and S_AUDIO_NOW
        sta S_AUDIO_EDGE
        lda S_AUDIO_NOW
        sta S_AUDIO_PREV
        lda #0
        sta S_INPUT_HIT
        ; S_HIT is cleared each frame; invulnerability gates actual damage.
        ; Native SFX priority protects pending music and the music latch.
        lda S_HIT
        and #1
        beq .boss_hit_sfx
        lda #STOCK_SFX_PLAYER_HIT
        jsr STOCK_SFX_COMMAND
        rts
.boss_hit_sfx:
        ; The cooldown is set to 40 only on a newly accepted vulnerable hit.
        ; Other frames decrement it before processing the boss. Player damage
        ; takes precedence if both events occur in the same frame.
        lda S_BOSS_IHIT
        cmp #40
        bne mech_audio_dispatch
        lda #STOCK_SFX_ENEMY_HIT
        jmp STOCK_SFX_COMMAND

; One edge-triggered mechanism sound at most, with a 12-frame cooldown.
; Damage and accepted boss hits bypass this lower priority path.
mech_audio_dispatch:
        lda S_AUDIO_DELAY
        bne .done
        lda S_AUDIO_EDGE
        and #MECH_CLANK
        beq .switch
        lda #STOCK_SFX_CLANK
        bne .play
.switch:
        lda S_AUDIO_EDGE
        and #MECH_SWITCH
        beq .swish
        lda #STOCK_SFX_SWITCH
        bne .play
.swish:
        lda S_AUDIO_EDGE
        and #MECH_SWISH
        beq .done
        lda #STOCK_SFX_SWISH
.play:
        ldx #12
        stx S_AUDIO_DELAY
        jmp STOCK_SFX_COMMAND
.done:
        rts

mech_sound_mark:
        ora S_AUDIO_NOW
        sta S_AUDIO_NOW
        rts

; A is triangle displacement; X is sound class. Mark the turn only.
mech_turn_audio:
        pha
        lda S_TMP2
        beq .mark
        cmp S_TMP1
        bne .done
.mark:
        txa
        jsr mech_sound_mark
.done:
        pla
        rts

; ---------------------------------------------------------------------------
; eng_actors_walk - iterate the current stage's actor pool.
; ---------------------------------------------------------------------------
eng_actors_walk:
        lda S_STAGE
        cmp #MAX_STAGES
        bcs .done
        asl a
        asl a
        tay
        lda ACT_TABLE + 2,y
        sta S_ACTOR_CNT
        beq .done
        lda ACT_TABLE + 0,y
        sta S_ACTOR_X
        lda ACT_TABLE + 1,y
        sta S_ACTOR_X + 1
        lda #0
        sta S_LOOP
.loop:
        ldx S_ACTOR_X
        ldy #10
        jsr act_read
        cmp S_ROW
        bne .next
        ldy #0
        jsr act_read
        cmp #1
        bne .next
        ldy #1
        jsr act_read
        jsr eng_mechanism
.next:
        lda S_ACTOR_X
        clc
        adc #ACTOR_RECORD
        sta S_ACTOR_X
        bcc .offset_ok
        inc S_ACTOR_X + 1
.offset_ok:
        inc S_LOOP
        lda S_LOOP
        cmp S_ACTOR_CNT
        bcc .loop
.done:
        rts

; A = behaviour 1..9, S_PTR = record
eng_mechanism:
        cmp #1
        bne .m2
        jmp mech_steam
.m2:
        cmp #2
        bne .m3
        jmp mech_platform
.m3:
        cmp #3
        bne .m4
        jmp mech_water
.m4:
        cmp #4
        bne .m5
        jmp mech_conveyor
.m5:
        cmp #5
        bne .m6
        jmp mech_press
.m6:
        cmp #6
        bne .m7
        jmp mech_electric
.m7:
        cmp #7
        bne .m8
        jmp mech_gear
.m8:
        cmp #8
        bne .m9
        jmp mech_crane
.m9:
        cmp #9
        bne .mend
        jmp mech_wind
.mend:
        rts

; load x,y and p0..p2 from the record at S_PTR into S_BX/S_BY/S_P0..S_P2
mech_load:
        ldx S_ACTOR_X
        ldy #2
        jsr act_read
        sta S_BX
        ldy #3
        jsr act_read
        sta S_BY
        ldy #4
        jsr act_read
        sta S_P0
        ldy #5
        jsr act_read
        sta S_P1
        ldy #6
        jsr act_read
        sta S_P2
        rts

 ; X = period (nonzero), return full 16-bit frame modulo period.
; Fixed 16 iterations; no new state. Preserve X, clobber Y and scratch.
act_mod:
        stx S_TMP1
        lda S_FRAME
        sta S_TMP2
        lda S_FRAME + 1
        sta S_TMP0
        lda #0
        ldy #16
.loop:
        asl S_TMP2
        rol S_TMP0
        rol a
        bcs .subtract
        cmp S_TMP1
        bcc .next
.subtract:
        sec
        sbc S_TMP1
.next:
        dey
        bne .loop
        rts

; append a rect: S_BX, S_BY, S_TMP1=type, S_TMP0=size
act_rect:
        ldx S_RECT_COUNT
        cpx #4
        bcs .full
        txa
        asl a
        asl a
        tax
        lda S_BX
        sta S_RECTS,x
        inx
        lda S_BY
        sta S_RECTS,x
        inx
        lda S_TMP1
        sta S_RECTS,x
        inx
        lda S_TMP0
        sta S_RECTS,x
        inc S_RECT_COUNT
.full:
        rts

; A = size -> A = width, X = height
act_size:
        tax
        lda SIZE_W,x
        pha
        lda SIZE_H,x
        tax
        pla
        rts

; overlap test: S_BX/S_BY/S_TMP0=size vs player box ($C0,$C2)
; returns C=1 when overlapping
act_player_overlap:
        lda S_TMP0
        jsr act_size
        sta S_TMP1              ; width
        stx S_TMP2              ; height
        ; horizontal: bx + w > px  and bx < px + 8
        lda S_BX
        clc
        adc S_TMP1
        cmp PLAYER_X
        bcc .no
        beq .no
        lda PLAYER_X
        clc
        adc #8
        cmp S_BX
        bcc .no
        beq .no
        ; vertical: by - h < py  and by > py - 16
        lda S_BY
        sec
        sbc S_TMP2
        cmp PLAYER_FOOT_Y
        bcs .no
        lda PLAYER_FOOT_Y
        sec
        sbc #16
        cmp S_BY
        bcs .no
        sec
        rts
.no:
        clc
        rts

act_damage:
        lda S_IFRAME
        bne .done
        lda #90
        sta S_IFRAME
        lda S_HIT
        ora #1
        sta S_HIT
        lda S_HP
        beq .dead
        sec
        sbc #1
        sta S_HP
        bne .done
.dead:
        lda S_HIT
        ora #$80
        sta S_HIT
.done:
        rts

; hazard at S_BX/S_BY with size A: append rect then damage if overlapping
act_hazard:
        sta S_TMP0
        lda #RECT_HAZARD
        sta S_TMP1
        jsr act_rect
        lda S_TMP0
        jsr act_player_overlap
        bcc .done
        jsr act_damage
.done:
        rts

 ; Return C=1 only for a rider on the 32x8 moving surface.
; All dynamic transports share the same screen-space contact test.
; Requires platform coordinates in S_BX/S_BY; clobbers only A/flags.
act_platform_rider:
        lda S_BY
        sec
        sbc #8
        cmp PLAYER_FOOT_Y
        beq .foot_ok
        bcs .no
.foot_ok:
        lda S_BY
        clc
        adc #2
        cmp PLAYER_FOOT_Y
        bcc .no
        ; Player's 8-pixel footprint must intersect the 32-pixel platform.
        lda PLAYER_X
        clc
        adc #8
        cmp S_BX
        bcc .no
        beq .no
        lda S_BX
        clc
        adc #32
        cmp PLAYER_X
        bcc .no
        beq .no
        sec
        rts
.no:
        clc
        rts

; platform at S_BX/S_BY size A
act_platform:
        sta S_TMP0
        lda #RECT_PLATFORM
        sta S_TMP1
        jsr act_rect
        rts

; ---------------------------------------------------------------------------
; Mechanisms
; ---------------------------------------------------------------------------
mech_steam:
        jsr mech_load
        lda S_P0
        beq .done
        tax
        jsr act_mod
        sta S_TMP0              ; t
        lda S_P0
        sec
        sbc S_P1
        sta S_TMP1              ; closed length
        lda S_TMP0
        cmp S_TMP1
        bcc .closed
        ; open: vent height p2 above the base
        lda #MECH_SWISH
        jsr mech_sound_mark
        lda S_BX
        sec
        sbc #8
        sta S_BX
        lda #3
        jsr act_hazard
        jmp .done
.closed:
        ; warning in the last 16 frames before opening
        lda S_TMP1
        sec
        sbc #16
        bcc .done
        cmp S_TMP0
        bcs .done
        lda S_EFFECT
        ora #1
        sta S_EFFECT
.done:
        rts

; triangle wave: value = ((frame >> S_P0) & S_P1) mirrored, minus half.
; Returns a signed byte in A.  S_P1 must be 2^n-1.
act_triangle:
        lda S_FRAME
        ldx S_P0
        beq .shifted
.shift:
        lsr a
        dex
        bne .shift
.shifted:
        and S_P1
        sta S_TMP2
        lda S_P1
        lsr a
        sta S_TMP1
        lda S_TMP2
        cmp S_TMP1
        bcc .mirror
        lda S_P1
        sec
        sbc S_TMP2
.mirror:
        sec
        sbc S_TMP1
        rts

mech_platform:
        jsr mech_load
        lda S_P0
        sta S_TMP0              ; axis
        lda S_P1
        sta S_P0                ; shift
        lda S_P2
        sta S_P1                ; mask
        jsr act_triangle
        ldx #MECH_SWITCH
        jsr mech_turn_audio
        sta S_P2                ; current displacement
        ; Native player physics stays untouched. Publish only the platform's
        ; measured one-frame movement for the shared native adapter.
        lda S_FRAME
        pha
        sec
        sbc #1
        sta S_FRAME
        jsr act_triangle
        sta S_TMP2              ; previous displacement
        pla
        sta S_FRAME
        lda S_P2
        sec
        sbc S_TMP2
        sta S_P1                ; signed displacement delta
        lda S_TMP0
        beq .horizontal
        lda S_BY
        clc
        adc S_P2
        sta S_BY
        jsr act_platform_rider
        bcc .emit
        lda S_P1
        sta S_FORCE_Y
        jmp .emit
.horizontal:
        lda S_BX
        clc
        adc S_P2
        sta S_BX
        jsr act_platform_rider
        bcc .emit
        lda S_P1
        sta S_FORCE_X
.emit:
        lda #1
        jsr act_platform
        rts

mech_water:
        jsr mech_load
        lda S_FRAME + 1
        sta S_TMP1
        lda S_FRAME
        ldx S_P1
        beq .level
.shift:
        lsr S_TMP1
        ror a
        dex
        bne .shift
.level:
        sta S_TMP0
        lda S_TMP1
        bne .saturated
        lda S_P0
        sec
        sbc S_TMP0
        bcs .positive
.saturated:
        lda #0
.positive:
        sta S_WATER
        ; Warn one tile before water contact, before damage can take priority.
        lda PLAYER_FOOT_Y
        clc
        adc #16
        bcs .water_near
        cmp S_WATER
        bcc .damage_check
.water_near:
        lda #MECH_SWISH
        jsr mech_sound_mark
.damage_check:
        lda PLAYER_FOOT_Y
        cmp S_WATER
        bcc .done
        lda S_EFFECT
        ora #2
        sta S_EFFECT
        lda PLAYER_X
        sta S_BX
        lda S_WATER
        sta S_BY
        lda #4
        jsr act_rect_water
.done:
        rts

; Water contact is a half-plane, not a 32-pixel rectangle above the surface.
act_rect_water:
        sta S_TMP0
        lda #RECT_HAZARD
        sta S_TMP1
        jsr act_rect
        jmp act_damage

mech_conveyor:
        jsr mech_load
        lda #1
        jsr act_platform
        jsr act_platform_rider
        bcc .done
        lda S_P1
        ldx S_P0
        cpx #0
        beq .right
        eor #$FF
        clc
        adc #1
.right:
        sta S_FORCE_X
        lda #MECH_SWITCH
        jsr mech_sound_mark
.done:
        rts

mech_press:
        jsr mech_load
        lda S_P0
        beq .done
        tax
        jsr act_mod
        sta S_TMP0
        lda S_P0
        sec
        sbc S_P1
        sta S_TMP1              ; up length
        lda S_TMP0
        cmp S_TMP1
        bcc .warning
        ; down: crusher above the base
        lda #MECH_CLANK
        jsr mech_sound_mark
        lda S_BX
        sec
        sbc #16
        sta S_BX
        lda #2
        jsr act_hazard
        jmp .done
.warning:
        lda S_TMP1
        sec
        sbc #16
        bcc .done
        cmp S_TMP0
        bcs .done
        lda S_EFFECT
        ora #1
        sta S_EFFECT
.done:
        rts

mech_electric:
        jsr mech_load
        lda S_P0
        beq .done
        tax
        jsr act_mod
        sta S_TMP0
        lda S_P0
        sec
        sbc S_P1
        sta S_TMP1
        lda S_TMP0
        cmp S_TMP1
        bcs .on
        lda S_TMP1
        sec
        sbc #16
        bcc .done
        cmp S_TMP0
        bcs .done
        lda S_EFFECT
        ora #1
        sta S_EFFECT
        jmp .done
.on:
        lda #MECH_SWITCH
        jsr mech_sound_mark
        lda S_BX
        sec
        sbc #8
        sta S_BX
        lda #3
        jsr act_hazard
.done:
        rts

mech_gear:
        jsr mech_load
        jsr act_triangle
        ldx #MECH_CLANK
        jsr mech_turn_audio
        clc
        adc S_BX
        sta S_BX
        lda #0
        jsr act_hazard
        rts

mech_crane:
        jsr mech_load
        jsr act_triangle
        ldx #MECH_SWITCH
        jsr mech_turn_audio
        sta S_P2                ; current displacement
        lda S_FRAME
        pha
        sec
        sbc #1
        sta S_FRAME
        jsr act_triangle
        sta S_TMP0              ; previous displacement
        pla
        sta S_FRAME
        lda S_TMP0
        sec
        sbc S_P2
        sta S_P1                ; actual vertical delta (up AND down)
        lda S_BY
        sec
        sbc S_P2
        sta S_BY
        jsr act_platform_rider
        bcc .emit
        lda S_P1
        sta S_FORCE_Y
.emit:
        lda #1
        jsr act_platform
        rts

mech_wind:
        jsr mech_load
        lda S_P0
        beq .done
        tax
        jsr act_mod
        sta S_TMP0
        lda S_P0
        sec
        sbc S_P1
        sta S_TMP1
        lda S_TMP0
        cmp S_TMP1
        bcc .done
        lda S_EFFECT
        ora #4
        sta S_EFFECT
        lda #MECH_SWISH
        jsr mech_sound_mark
        lda #2
        sta S_FORCE_X
        lda S_P2
        beq .done
        lda #$FE
        sta S_FORCE_X
.done:
        rts

; ---------------------------------------------------------------------------
; Boss state machine
; ---------------------------------------------------------------------------
; A = phase field offset -> A = value from the boss record.
; index = boss_id*32 + 2 + (phase-1)*6 + field, always below 256.
boss_phase_field:
        sta S_TMP0
        lda S_BOSS_PHASE
        sec
        sbc #1
        asl a
        sta S_TMP1
        asl a
        clc
        adc S_TMP1
        clc
        adc S_TMP0
        clc
        adc #2
        sta S_TMP1
        lda S_BOSS_ID
        asl a
        asl a
        asl a
        asl a
        asl a
        clc
        adc S_TMP1
        tax
        lda ACT_BOSS,x
        rts

eng_boss_update:
        lda S_BOSS_STATE
        bne .active
        rts
.active:
        cmp #STATE_CLEARED
        bne .go
        rts
.go:
        ; damage input during a vulnerable window
        lda S_BOSS_FLAGS
        and #BOSS_VULN
        beq .timer
        lda S_INPUT_HIT
        beq .timer
        lda S_BOSS_IHIT
        bne .timer
        lda #40
        sta S_BOSS_IHIT
        lda S_BOSS_HP
        sec
        sbc #1
        sta S_BOSS_HP
        bne .phase_check
        lda S_BOSS_FLAGS
        ora #BOSS_CLEARED
        and #$FF - BOSS_VULN
        sta S_BOSS_FLAGS
        lda #STATE_CLEARED
        sta S_BOSS_STATE
        lda #1
        sta S_EXIT
        rts
.phase_check:
        ; second phase at half health, once
        lda S_BOSS_HP
        asl a
        cmp S_BMAXHP
        bcs .timer
        lda S_BOSS_PHASE
        cmp #2
        bcs .timer
        lda #2
        sta S_BOSS_PHASE
        lda S_AMMO
        clc
        adc #2
        cmp #10
        bcc .store_ammo
        lda #9
.store_ammo:
        sta S_AMMO
.timer:
        lda S_BOSS_TIMER
        beq .advance
        dec S_BOSS_TIMER
        rts
.advance:
        lda S_BOSS_STATE
        cmp #STATE_ATTACK
        beq .to_vuln
        cmp #STATE_VULN
        beq .to_intro
        ; The first attack starts the fight theme. Later attack cycles and
        ; phase changes retain it; no repeated music calls or private APU writes.
        lda S_BOSS_FLAGS
        and #BOSS_MUSIC_STARTED
        bne .fight_music_ready
        lda S_BOSS_FLAGS
        ora #BOSS_MUSIC_STARTED
        sta S_BOSS_FLAGS
        ldx S_BOSS_ID
        cpx #1
        bcc .fight_music_ready
        cpx #5
        bcs .fight_music_ready
        lda BOSS_FIGHT_CUES,x
        jsr STOCK_SOUND_COMMAND
.fight_music_ready:
        lda #STATE_ATTACK
        sta S_BOSS_STATE
        lda #0
        jsr boss_phase_field
        sta S_BOSS_TIMER
        rts
.to_vuln:
        lda #STATE_VULN
        sta S_BOSS_STATE
        lda S_BOSS_FLAGS
        ora #BOSS_VULN
        sta S_BOSS_FLAGS
        lda #3
        jsr boss_phase_field
        sta S_BOSS_TIMER
        rts
.to_intro:
        lda #STATE_INTRO
        sta S_BOSS_STATE
        lda S_BOSS_FLAGS
        and #$FF - BOSS_VULN
        sta S_BOSS_FLAGS
        lda #2
        jsr boss_phase_field
        sta S_BOSS_TIMER
.done:
        rts

; attack rendering: position and one hazard rect while attacking
eng_boss_attack:
        lda S_BOSS_STATE
        cmp #STATE_ATTACK
        beq .check
.restore:
        rts
.check:
        lda S_BOSS_FLAGS
        and #BOSS_ACTIVE
        beq .restore
        lda #1
        jsr boss_phase_field
        cmp #1
        beq .emerge
        cmp #2
        beq .jump
        cmp #3
        beq .dash
        jmp .slam
.emerge:
        ; rises from the burrow during the first half of the attack
        lda S_BBASE_X
        sta S_BX
        lda S_BBASE_Y
        sta S_BY
        lda S_BOSS_TIMER
        cmp #20
        bcs .emerge_low
        lda S_BY
        sec
        sbc #24
        sta S_BY
        jmp .hazard
.emerge_low:
        lda S_BY
        sec
        sbc #8
        sta S_BY
        jmp .hazard
.jump:
        lda S_BBASE_X
        sta S_BX
        lda S_BBASE_Y
        sec
        sbc #32
        sta S_BY
        jmp .hazard
.dash:
        lda S_BBASE_X
        clc
        adc S_BOSS_TIMER
        sta S_BX
        lda S_BBASE_Y
        sec
        sbc #16
        sta S_BY
        jmp .hazard
.slam:
        lda S_BBASE_X
        sta S_BX
        lda S_BBASE_Y
        sec
        sbc #16
        sta S_BY
        jmp .hazard
.hazard:
        lda #2
        jsr act_hazard
        rts
.restore:
        ; idle boss body is not a hazard
        rts
