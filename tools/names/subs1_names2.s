! SUBS1.BIN (Vol. 2 name entry) extension: player names typed in Latin letters are kept as plain
! ASCII, up to 8 letters, in the Vol. 3 name-block format (tools/names on main):
!   +0 u32  count of mirror characters in the SJIS field (min(len,3))
!   +4 u32  MAGIC
!   +8      ASCII name, NUL terminated, at most 8 letters
! The game's screen keeps its 3 + 3 slots. While a name is Latin, the slots mirror its first 3
! letters (so the game's own checks and the confirm routine keep working) and the name box is
! redrawn with the whole name in a 6x13 pixel font (field.fnt, X11 misc-fixed, public domain).
! Linked just past SUBS1's end (0x06055700); apply_names2.py redirects the game's literal-pool words here.
!
! Game data used (SUBS1 at 0x06036bc0):
!   @0x06055254 = G, the name screen's state:  G+0x5c / G+0x60 surname / given-name box objects,
!   G+0x6c slot index (0-2 surname, 3-5 given name, 6 = done), G+0x74 / G+0x78 the two name blocks.
!   A box object holds its SJIS string at +0x154, width in px at +0x14c, height at +0x150, and its
!   VDP1 VRAM slot at +0x17c (pixels at 0x25c75020 + slot * 0x600, 4 bpp).

        .set GP,      0x06055254
        .set MAGIC,   0xA54E4D21
        .set MAXLEN,  8
        .set NAME_BUDGET, 64            ! px in the dialogue font: wrap.NAME_PX
        .set O_INS,   0x0603fe98        ! put n characters into a box at a slot (r4 ?, r5 box, r6 slot, r7 n, @r15 chars)
        .set O_DRAW,  0x060394ac        ! set a box's string and draw it (r4 box, r5 string)
        .set O_SND,   0x0603f4d8        ! sound effect (r4, r5)
        .set O_COMMIT, 0x0603fcf8       ! confirm: store both names (r4 surname, r5 given name)
        .set O_REDRAW, 0x0603ff54       ! redraw a box from its string (r4 ?, r5 box)
        .set BS_RET,  0x06041e4c        ! return address of the sound call made by the B (back) button

        .text
        .global my_insert, my_draw, my_bs, my_commit, my_clr, kprw

! ---------------------------------------------------------------- field lookup
! field: r4 = box object -> r8 = its Latin name (same layout as a name block: count, MAGIC,
! ASCII), r9 = box object, r11 = first slot (0 or 3), T = found
! (uses r0, r1)
field:
        mov.l   L_G,r1
        mov.l   @r1,r1
        mov     #0x5c,r0
        mov.l   @(r0,r1),r0
        cmp/eq  r4,r0
        bf      1f
        mov.l   L_ascS,r8
        mov     r4,r9
        mov     #0,r11
        rts
        clrt
1:      mov     #0x60,r0
        mov.l   @(r0,r1),r0
        cmp/eq  r4,r0
        bf      2f
        mov.l   L_ascG,r8
        mov     r4,r9
        mov     #3,r11
        rts
        clrt
2:      rts
        sett                            ! (T is inverted below: clear = found)

is_asc:                                 ! r8 block -> T = ASCII (uses r0, r1)
        mov.l   @(4,r8),r0
        mov.l   L_magic,r1
        rts
        cmp/eq  r1,r0

strlen:                                 ! r4 -> r0 (uses r1)
        mov     #-1,r0
1:      mov.b   @r4+,r1
        tst     r1,r1
        bf/s    1b
        add     #1,r0
        rts
        nop

! a2sj: r4 ASCII -> r0 full-width SJIS (uses r1-r3)
a2sj:
        mov     r4,r0
        add     #-65,r0
        mov     #26,r2
        cmp/hs  r2,r0
        bt      1f
        mov.w   W_8260,r1
        rts
        add     r1,r0
1:      mov     r4,r0
        add     #-97,r0
        cmp/hs  r2,r0
        bt      2f
        mov.w   W_8281,r1
        rts
        add     r1,r0
2:      mov     r4,r0
        add     #-48,r0
        mov     #10,r2
        cmp/hs  r2,r0
        bt      3f
        mov.w   W_824f,r1
        rts
        add     r1,r0
3:      mova    punct,r0
        mov     r0,r1
4:      mov.w   @r1+,r0
        mov.w   @r1+,r2
        tst     r0,r0
        bt      5f
        cmp/eq  r4,r2
        bf      4b
5:      rts
        extu.w  r0,r0

! mirror: r8 block, r9 box -> box string = first 3 letters, full width, padded with spaces
! (uses r0-r7)
mirror:
        sts.l   pr,@-r15
        mov     r8,r5
        add     #8,r5
        mov.w   W_154,r6
        add     r9,r6                   ! r6 = box + 0x154
        mov     #3,r7
1:      mov.b   @r5,r4
        extu.b  r4,r4
        tst     r4,r4
        bt      2f
        bsr     a2sj
        add     #1,r5
        bra     3f
        nop
2:      mov.w   W_8140,r0
3:      mov.b   r0,@(1,r6)
        shlr8   r0
        mov.b   r0,@r6
        dt      r7
        bf/s    1b
        add     #2,r6
        mov     #0,r0
        mov.b   r0,@r6
        lds.l   @r15+,pr
        rts
        nop

        .align 2
L_G:      .long GP
L_magic:  .long MAGIC
L_ascS:   .long ascS
L_ascG:   .long ascG
W_8140: .short 0x8140
W_154:  .short 0x0154
W_8260: .short 0x8260
W_8281: .short 0x8281
W_824f: .short 0x824f
        .align 2
punct:  .short 0x8140, 0x20     ! space
        .short 0x817c, 0x2d     ! -
        .short 0x815d, 0x2d     ! hyphen
        .short 0x815b, 0x2d     ! long vowel mark, as a dash
        .short 0x8144, 0x2e     ! .
        .short 0x8166, 0x27     ! '
        .short 0x8165, 0x27     ! '
        .short 0x8149, 0x21     ! !
        .short 0x8148, 0x3f     ! ?
        .short 0x8195, 0x26     ! &
        .short 0, 0

! ---------------------------------------------------------------- typing a character
! wrapper for O_INS. For a name box and a Latin character: add it to the ASCII name, refresh the
! 3-slot mirror and keep the slot index inside the box until the name has 8 letters.
my_insert:
        sts.l   pr,@-r15
        mov.l   r8,@-r15
        mov.l   r9,@-r15
        mov.l   r10,@-r15
        mov.l   r11,@-r15
        mov.l   r12,@-r15
        mov.l   r13,@-r15
        mov.l   r14,@-r15
        mov     r4,r12
        mov     r5,r13
        mov     r6,r14
        mov     r7,r10
        bsr     field
        mov     r5,r4
        bt      ins_orig                ! not a name box
        mov.l   @(32,r15),r1            ! the character (SJIS, 2 bytes)
        mov.b   @r1,r0
        extu.b  r0,r4
        shll8   r4
        mov.b   @(1,r1),r0
        extu.b  r0,r0
        or      r0,r4
        bsr     is_asc
        nop
        movt    r5                      ! r5 = already Latin
        mov.l   r4,@-r15
        bsr     sj2a
        nop
        mov.l   @r15+,r4
        tst     r0,r0
        bf      ins_latin
        bsr     is_asc                  ! a Japanese character: leave Latin mode, then the original
        nop
        bf      ins_orig
        mov     #0,r0
        mov.l   r0,@r8
        mov.l   r0,@(4,r8)
        mov.b   r0,@(8,r8)
        bsr     mirror
        nop
        mov.l   L1_G,r1                  ! start the box again from its first slot
        mov.l   @r1,r1
        mov     #0x6c,r0
        mov.l   r11,@(r0,r1)
        mov     #0,r14
ins_orig:
        mov     r12,r4
        mov     r13,r5
        mov     r14,r6
        mov     r10,r7
        mov.l   @r15+,r14
        mov.l   @r15+,r13
        mov.l   @r15+,r12
        mov.l   @r15+,r11
        mov.l   @r15+,r10
        mov.l   @r15+,r9
        mov.l   @r15+,r8
        lds.l   @r15+,pr
        mov.l   L_oins,r0
        jmp     @r0
        nop
ins_latin:
        mov     r0,r10                  ! r10 = ASCII character
        bsr     is_asc
        nop
        bt      1f
        mov.l   L1_magic,r1              ! first Latin letter: the box becomes a Latin name
        mov.l   r1,@(4,r8)
        mov     #0,r0
        mov.b   r0,@(8,r8)
1:      mov     r8,r4
        bsr     strlen
        add     #8,r4
        mov     #MAXLEN,r1
        cmp/hs  r1,r0
        bt      ins_full
        mov     r8,r2
        add     #8,r2
        add     r0,r2
        mov.b   r10,@r2
        mov     #0,r1
        add     #1,r2
        mov.b   r1,@r2
        add     #1,r0
        mov     r0,r13                  ! r13 = new length
        mov.l   r2,@-r15                ! the name must fit the dialogue's budget (wrap.NAME_PX)
        mov     r8,r4
        bsr     kpr_width
        add     #8,r4
        mov.l   @r15+,r2
        mov.l   L1_budget,r1
        cmp/hi  r1,r0
        bf      7f
        mov     #0,r1                   ! too wide: take the letter back, the box is full
        add     #-1,r2
        bra     ins_full
        mov.b   r1,@r2
7:      mov     r13,r0
        mov     #3,r1
        cmp/hs  r1,r0
        bf      2f
        mov     r1,r0
2:      mov.l   r0,@r8                  ! count of mirrored characters
        bsr     mirror
        nop
        mov     r9,r4                   ! draw it now: the original only redraws a changed slot
        mov.w   W_154c,r5
        bsr     my_draw
        add     r9,r5
        ! slot to redraw: min(len, 3) - 1; the caller adds 1 to the slot index afterwards
        mov     r13,r6
        mov     #3,r1
        cmp/hs  r1,r6
        bf      3f
        mov     r1,r6
3:      add     #-1,r6
        mov     r13,r1                  ! slot index after the caller's +1:
        mov     #MAXLEN,r2              !   first slot + min(len, 2), or the next box when full
        cmp/hs  r2,r1
        bt      4f
        mov     #2,r2
        cmp/hs  r2,r1
        bf      5f
        mov     r2,r1
5:      add     r11,r1
        bra     6f
        add     #-1,r1
4:      mov     r11,r1
        add     #2,r1
6:      mov.l   L1_G,r2
        mov.l   @r2,r2
        mov     #0x6c,r0
        mov.l   r1,@(r0,r2)
        mov     r9,r5                   ! then the original, with the mirror's own character (no change)
        mov.w   W_154b,r1
        add     r9,r1
        mov     r6,r0
        add     r0,r0
        add     r0,r1                   ! r1 = box string + 2 * slot
        mov.l   r1,@(32,r15)
        mov     r12,r4
        mov     #1,r7
        mov.l   @r15+,r14
        mov.l   @r15+,r13
        mov.l   @r15+,r12
        mov.l   @r15+,r11
        mov.l   @r15+,r10
        mov.l   @r15+,r9
        mov.l   @r15+,r8
        lds.l   @r15+,pr
        mov.l   L_oins,r0
        jmp     @r0
        nop
ins_full:                               ! 8 letters already: move on to the next box
        mov     r11,r1
        add     #2,r1
        mov.l   L1_G,r2
        mov.l   @r2,r2
        mov     #0x6c,r0
        mov.l   r1,@(r0,r2)
        mov.l   @r15+,r14
        mov.l   @r15+,r13
        mov.l   @r15+,r12
        mov.l   @r15+,r11
        mov.l   @r15+,r10
        mov.l   @r15+,r9
        mov.l   @r15+,r8
        lds.l   @r15+,pr
        rts
        nop

        .align 2
L_oins:   .long O_INS
L1_G:     .long GP
L1_magic: .long MAGIC
L1_budget: .long NAME_BUDGET
W_154b: .short 0x0154
W_154c: .short 0x0154
        .align 2

! sj2a: r4 SJIS code, r5 = field already Latin -> r0 ASCII or 0 (uses r1-r3)
sj2a:
        mov.w   W3_8260,r1
        extu.w  r1,r1
        mov     r4,r0
        sub     r1,r0
        mov     #26,r2
        cmp/hs  r2,r0
        bt      1f
        rts
        add     #65,r0
1:      mov.w   W3_8281,r1
        extu.w  r1,r1
        mov     r4,r0
        sub     r1,r0
        cmp/hs  r2,r0
        bt      2f
        rts
        add     #97,r0
2:      mov.w   W3_824f,r1
        extu.w  r1,r1
        mov     r4,r0
        sub     r1,r0
        mov     #10,r2
        cmp/hs  r2,r0
        bt      3f
        rts
        add     #48,r0
3:      tst     r5,r5                   ! punctuation and space only inside a Latin name
        bt      5f
        mova    punct3,r0
        mov     r0,r1
4:      mov.w   @r1+,r2
        extu.w  r2,r2
        tst     r2,r2
        bt      5f
        mov.w   @r1+,r3
        cmp/eq  r4,r2
        bf      4b
        rts
        mov     r3,r0
5:      rts
        mov     #0,r0

        .align 2
W3_8260: .short 0x8260
W3_8281: .short 0x8281
W3_824f: .short 0x824f
        .align 2
punct3: .short 0x8140, 0x20     ! space (as in Vol. 3, punctuation and space only inside a Latin name)
        .short 0x817c, 0x2d
        .short 0x815d, 0x2d
        .short 0x815b, 0x2d
        .short 0x8144, 0x2e
        .short 0x8166, 0x27
        .short 0x8165, 0x27
        .short 0x8149, 0x21
        .short 0x8148, 0x3f
        .short 0x8195, 0x26
        .short 0, 0

! kpr_width: r4 string -> r0 width in the dialogue font (uses r1-r3)
kpr_width:
        mov     #0,r0
        mov.l   L4_kprw,r3
1:      mov.b   @r4+,r1
        extu.b  r1,r1
        tst     r1,r1
        bt      2f
        add     #-32,r1
        mov     #95,r2
        cmp/hs  r2,r1
        bt      1b
        add     r3,r1
        mov.b   @r1,r1
        extu.b  r1,r1
        bra     1b
        add     r1,r0
2:      rts
        nop
        .align 2
L4_kprw: .long kprw

! ---------------------------------------------------------------- drawing a name box
! wrapper for O_DRAW (r4 box, r5 string): draw as the game does; then, for a Latin name, replace
! the box's pixels with the whole name in the small font. The confirm screen re-creates the boxes
! from the stored names: that must not drop the Latin names typed so far.
my_draw:
        sts.l   pr,@-r15
        mov.l   r8,@-r15
        mov.l   r9,@-r15
        mov.l   r10,@-r15
        mov.l   r11,@-r15
        mov.l   r12,@-r15
        mov.l   r13,@-r15
        mov.l   r14,@-r15
        mov     r4,r12
        mov.l   L2_G,r1                 ! given name first: a box created from the stored surname shows
        mov.l   @r1,r1                  ! the given name instead, and the other way round
        mov.l   L2_80,r0
        mov.l   @(r0,r1),r2             ! r2 = stored surname, r2 + 8 = stored given name
        cmp/eq  r2,r5
        bf/s    4f
        add     #8,r2
        bra     5f
        mov     r2,r5
4:      cmp/eq  r2,r5
        bf      5f
        add     #-8,r5
5:      mov.l   L2_odraw,r0
        jsr     @r0
        mov     r5,r13
        mov     r0,r10                  ! result
        bsr     field
        mov     r12,r4
        bf      d_blk
        mov.l   L2_G,r1                 ! a box being created: known by its template, the stored name
        mov.l   @r1,r1
        mov.l   L2_80,r0
        mov.l   @(r0,r1),r2
        cmp/eq  r2,r13
        bf      1f
        mov     #0x74,r0
        mov.l   @(r0,r1),r3
        mov.l   L2_ascG,r8              ! the stored surname goes in the second box
        bra     d_blk2
        nop
1:      add     #8,r2
        cmp/eq  r2,r13
        bf      d_out
        mov     #0x78,r0
        mov.l   @(r0,r1),r3
        mov.l   L2_ascS,r8              ! the stored given name in the first
d_blk2: mov     r12,r9                  ! take the stored name's Latin form, if it has one 
        mov.l   @(4,r3),r0
        mov.l   L2_magic,r1
        cmp/eq  r1,r0
        bf      d_blk                   ! (a Latin name already being typed is kept)
        mov     #20,r2
        mov     r8,r1
3:      mov.b   @r3+,r0
        mov.b   r0,@r1
        dt      r2
        bf/s    3b
        add     #1,r1
d_blk:  bsr     is_asc
        nop
        bf      d_out
        bsr     drawbox
        nop
d_out:  mov     r10,r0
        mov.l   @r15+,r14
        mov.l   @r15+,r13
        mov.l   @r15+,r12
        mov.l   @r15+,r11
        mov.l   @r15+,r10
        mov.l   @r15+,r9
        mov.l   @r15+,r8
        lds.l   @r15+,pr
        rts
        nop

! drawbox: r8 block (ASCII), r9 box -> the name drawn into the box's VRAM (uses r0-r7, r11, r13, r14)
drawbox:
        sts.l   pr,@-r15
        mov.l   W2_14c,r0
        mov.l   @(r0,r9),r11            ! width px
        mov.l   W2_150,r0
        mov.l   @(r0,r9),r13            ! height
        mov     r11,r14
        shlr    r14                     ! bytes per row
        mov     #14,r1
        mul.l   r14,r1
        sts     macl,r6                 ! buffer size, room for the font's 13 rows
        mov.l   W2_bufsz,r1
        cmp/hi  r1,r6
        bt      9f
        mov.l   L2_buf,r4
        mov     r6,r5
        shlr2   r5
        mov     #0,r0
1:      mov.l   r0,@r4
        dt      r5
        bf/s    1b
        add     #4,r4
        mov.l   L2_par,r4
        mov.l   L2_buf,r0
        mov.l   r0,@r4                  ! dst
        mov.l   r14,@(4,r4)             ! stride
        mov     #0,r0
        mov.l   r0,@(8,r4)              ! x0
        mov.l   r0,@(12,r4)             ! y0
        mov.l   r11,@(16,r4)            ! max width
        mov     #1,r0
        mov.l   r0,@(20,r4)             ! centred
        mov     #2,r0
        mov.l   r0,@(24,r4)             ! 2 bpp levels
        mov.l   L2_ffont,r0
        mov.l   r0,@(28,r4)
        mov     r8,r0
        add     #8,r0
        bsr     draw_text
        mov.l   r0,@(32,r4)
        mov.l   W2_17c,r0               ! copy height rows to VRAM
        mov.l   @(r0,r9),r1
        mov.l   W2_600,r2
        mul.l   r2,r1
        sts     macl,r4
        mov.l   L2_vram,r1
        add     r1,r4
        mul.l   r14,r13
        sts     macl,r5
        shlr2   r5
        mov.l   L2_buf,r6
2:      mov.l   @r6+,r0
        mov.l   r0,@r4
        dt      r5
        bf/s    2b
        add     #4,r4
9:      lds.l   @r15+,pr
        rts
        nop

! ---------------------------------------------------------------- the B (back) button
! wrapper for the sound call O_SND. Called from BS_RET's call site, after the game has moved the
! slot index back by one: for a Latin name, delete its last letter instead.
my_bs:
        sts     pr,r0
        mov.l   L2_bsret,r1
        cmp/eq  r1,r0
        bt      1f
        mov.l   L2_osnd,r0
        jmp     @r0
        nop
1:      sts.l   pr,@-r15
        mov.l   r8,@-r15
        mov.l   r9,@-r15
        mov.l   r10,@-r15
        mov.l   r11,@-r15
        mov.l   r12,@-r15
        mov.l   r13,@-r15
        mov.l   r14,@-r15
        mov.l   L2_osnd,r0
        jsr     @r0
        nop
        mov.l   L2_G,r12
        mov.l   @r12,r12
        mov     #0x6c,r0
        mov.l   @(r0,r12),r1
        mov     #3,r2
        cmp/ge  r2,r1
        bt      2f
        mov     #0x5c,r0
        bra     3f
        mov.l   @(r0,r12),r4
2:      mov     #0x60,r0
        mov.l   @(r0,r12),r4
3:      bsr     field
        nop
        bt      b_out
        bsr     is_asc
        nop
        bf      b_out
        mov     r8,r4
        bsr     strlen
        add     #8,r4
        tst     r0,r0
        bt      b_out
        add     #-1,r0
        mov     r0,r13                  ! r13 = new length
        mov     r8,r1
        add     #8,r1
        add     r0,r1
        mov     #0,r2
        mov.b   r2,@r1
        tst     r13,r13
        bf      4f
        mov.l   r2,@(4,r8)              ! empty: no longer a Latin name
4:      mov     r13,r0
        mov     #3,r1
        cmp/hs  r1,r0
        bf      5f
        mov     r1,r0
5:      mov.l   r0,@r8
        bsr     mirror
        nop
        mov     r13,r1                  ! slot index = first slot + min(len, 2)
        mov     #2,r2
        cmp/hs  r2,r1
        bf      6f
        mov     r2,r1
6:      add     r11,r1
        mov     #0x6c,r0
        mov.l   r1,@(r0,r12)
        mov     r9,r4
        mov.l   W2_154,r5
        bsr     my_draw
        add     r9,r5
b_out:  mov.l   @r15+,r14
        mov.l   @r15+,r13
        mov.l   @r15+,r12
        mov.l   @r15+,r11
        mov.l   @r15+,r10
        mov.l   @r15+,r9
        mov.l   @r15+,r8
        lds.l   @r15+,pr
        rts
        nop

! ---------------------------------------------------------------- confirm
! wrapper for O_COMMIT (r4 first box string, r5 second box string). The player types the given name
! first: the first box (slots 0-2, G+0x5c) holds the given name and the second the surname, so the
! two are passed to the game's commit the other way round (surname, given name). The original stores the
! 3-letter mirrors and pre-draws their glyphs into the name blocks, over the ASCII names; put the
! ASCII names back afterwards (without trailing spaces).
my_commit:
        sts.l   pr,@-r15
        mov.l   r8,@-r15
        mov.l   r9,@-r15
        mov.l   r10,@-r15
        mov.l   r11,@-r15
        mov     r4,r10
        mov     r5,r11
        mov.l   L2_G,r9
        mov.l   @r9,r9
        mov.l   L2_ascS,r8              ! a box can be blank under its Latin name: mirror it again,
        bsr     is_asc                  ! so the game's empty-name check sees it
        nop
        bf      1f
        mov.l   r9,@-r15
        mov     #0x5c,r0
        mov.l   @(r0,r9),r9
        bsr     mirror
        nop
        mov.l   @r15+,r9
1:      mov.l   L2_ascG,r8
        bsr     is_asc
        nop
        bf      2f
        mov.l   r9,@-r15
        mov     #0x60,r0
        mov.l   @(r0,r9),r9
        bsr     mirror
        nop
        mov.l   @r15+,r9
2:      mov.l   L2_ascS,r8              ! the first box holds the given name, the second the surname
        mov.l   L2_saveG,r4
        bsr     save
        nop
        mov.l   L2_ascG,r8
        mov.l   L2_saveS,r4
        bsr     save
        nop
        mov     r11,r4
        mov.l   L2_ocommit,r0
        jsr     @r0
        mov     r10,r5
        mov     r0,r10
        cmp/pz  r0
        bf      c_neg                   ! -2 / -1: a name is empty
        mov     #0x74,r0
        mov.l   @(r0,r9),r8
        mov.l   L2_saveS,r4
        bsr     restore
        nop
        mov     #0x78,r0
        mov.l   @(r0,r9),r8
        mov.l   L2_saveG,r4
        bsr     restore
        nop
        bsr     do_tab
        nop
        bra     c_out
        nop
c_neg:  mov     #-3,r1                  ! called the other way round: -2 (surname, the second box, is
        sub     r10,r1                  ! empty) and -1 (the first box) swap, so the game deals with
        mov     r1,r10                  ! the box on screen that is empty
c_out:  mov     r10,r0
        mov.l   @r15+,r11
        mov.l   @r15+,r10
        mov.l   @r15+,r9
        mov.l   @r15+,r8
        lds.l   @r15+,pr
        rts
        nop

! do_tab (r9 = G): redraw the speaker plate @(G+0x70) (40x15, 4bpp, stride 20) with the
! ASCII given name (else the ASCII surname); untouched when neither name is ASCII
do_tab:
        sts.l   pr,@-r15
        mov     #0x78,r0
        mov.l   @(r0,r9),r2
        mov.l   @(4,r2),r0
        mov.l   L3_magic,r1
        cmp/eq  r1,r0
        bt      1f
        mov     #0x74,r0
        mov.l   @(r0,r9),r2
        mov.l   @(4,r2),r0
        cmp/eq  r1,r0
        bf      9f
1:      add     #8,r2                   ! r2 = name
        mov     #0x70,r0
        mov.l   @(r0,r9),r3             ! r3 = plate
        ! clear the inside: rows 1-13 -> f0 00 .. 00 0f
        mov     r3,r4
        add     #20,r4
        mov     #13,r5
2:      mov     #-16,r0
        mov.b   r0,@r4
        mov     #0,r0
        mov     #18,r6
        mov     r4,r7
        add     #1,r7
3:      mov.b   r0,@r7
        dt      r6
        bf/s    3b
        add     #1,r7
        mov     #15,r0
        mov.b   r0,@r7
        dt      r5
        bf/s    2b
        add     #20,r4
        mov.l   L3_par,r4
        mov.l   r2,@(32,r4)
        mov.l   r3,@r4
        mov     #20,r0
        mov.l   r0,@(4,r4)
        mov     #2,r0
        mov.l   r0,@(8,r4)
        mov     #1,r0
        mov.l   r0,@(12,r4)
        mov     #36,r0
        mov.l   r0,@(16,r4)
        mov     #1,r0
        mov.l   r0,@(20,r4)
        mov     #0,r0
        mov.l   r0,@(24,r4)
        mov.l   L3_tfont,r0
        bsr     draw_text
        mov.l   r0,@(28,r4)
9:      lds.l   @r15+,pr
        rts
        nop
        .align 2
L3_magic:  .long MAGIC
L3_par:    .long par
L3_tfont:  .long tab_font

! save: r8 block, r4 12-byte save area -> area = ASCII name (or empty) (uses r0-r3)
save:
        mov.l   @(4,r8),r0
        mov.l   L2_magic,r1
        cmp/eq  r1,r0
        mov     #0,r0
        bf/s    2f
        mov     r8,r1
        add     #8,r1
        mov     #9,r2
1:      mov.b   @r1+,r0
        mov.b   r0,@r4
        dt      r2
        bf/s    1b
        add     #1,r4
        rts
        nop
2:      rts
        mov.b   r0,@r4

! restore: r8 block, r4 save area: a saved name goes back into the block, trailing spaces trimmed
restore:
        mov.b   @r4,r0
        tst     r0,r0
        bt      9f
        mov.l   L2_magic,r1
        mov.l   r1,@(4,r8)
        mov     r8,r1
        add     #8,r1
        mov     r1,r3                   ! r3 = end of the last non-space
1:      mov.b   @r4+,r0
        mov.b   r0,@r1
        tst     r0,r0
        bt      2f
        add     #1,r1
        cmp/eq  #32,r0
        bt      1b
        bra     1b
        mov     r1,r3
2:      mov     #0,r0
        mov.b   r0,@r3
9:      rts
        nop

        .align 2
L2_G:      .long GP
L2_magic:  .long MAGIC
L2_odraw:  .long O_DRAW
L2_osnd:   .long O_SND
L2_bsret:  .long BS_RET
L2_ocommit: .long O_COMMIT
L2_saveS:  .long saveS
L2_ascS:   .long ascS
L2_ascG:   .long ascG
L2_saveG:  .long saveG
L2_buf:    .long buf
L2_par:    .long par
L2_ffont:  .long field_font
L2_vram:   .long 0x25c75020
L2_80:     .long 0x80
W2_14c:  .long 0x014c
W2_150:  .long 0x0150
W2_154:  .long 0x0154
W2_17c:  .long 0x017c
W2_600:  .long 0x0600
W2_bufsz: .long 1024

! ---------------------------------------------------------------- clearing a stored name
! wrapper for O_REDRAW where the game blanks both boxes because a returning player starts typing
! a new name: forget a stored Latin name too.
my_clr:
        sts.l   pr,@-r15
        mov.l   r8,@-r15
        mov.l   r9,@-r15
        mov.l   r11,@-r15
        mov.l   r4,@-r15
        mov.l   r5,@-r15
        bsr     field
        mov     r5,r4
        bt      1f
        mov     #0,r0
        mov.l   r0,@r8
        mov.l   r0,@(4,r8)
        mov.b   r0,@(8,r8)
1:      mov.l   @r15+,r5
        mov.l   @r15+,r4
        mov.l   @r15+,r11
        mov.l   @r15+,r9
        mov.l   @r15+,r8
        lds.l   @r15+,pr
        mov.l   L3_oredraw,r0
        jmp     @r0
        nop
        .align 2
L3_oredraw: .long O_REDRAW

! ---------------------------------------------------------------- from Vol. 3 (tools/names/subs1_names.s)
text_width:
        mov     #0,r0
1:      mov.b   @r4+,r1
        extu.b  r1,r1
        tst     r1,r1
        bt      2f
        add     #-32,r1
        mov     #95,r2
        cmp/hs  r2,r1
        bt      1b
        shll2   r1
        add     r5,r1
        add     #6,r1
        mov.b   @r1,r1
        extu.b  r1,r1
        bra     1b
        add     r1,r0
2:      rts
        nop

! next_valid: r4 -> r4 at the next char that has a glyph (or the NUL) (uses r1, r2)
next_valid:
        mov.b   @r4,r1
        extu.b  r1,r1
        tst     r1,r1
        bt      1f
        add     #-32,r1
        mov     #95,r2
        cmp/hs  r2,r1
        bf      1f
        bra     next_valid
        add     #1,r4
1:      rts
        nop

! draw_text(r4 = par): par = dst, stride, x0, y0, maxw, center, shift, font, string.
! Writes 4bpp pixels (high nibble = left). A string wider than maxw is squeezed to fit.
draw_text:
        sts.l   pr,@-r15
        mov.l   r8,@-r15
        mov.l   r9,@-r15
        mov.l   r10,@-r15
        mov.l   r11,@-r15
        mov.l   r12,@-r15
        mov.l   r13,@-r15
        mov.l   r14,@-r15
        mov     r4,r14
        mov.l   @(28,r14),r5
        mov.l   @(32,r14),r4
        bsr     text_width
        nop
        tst     r0,r0
        bt      dt_done
        mov     r0,r12                  ! r12 = T (source width)
        mov.l   @(16,r14),r1
        mov     r12,r11                 ! r11 = out width = min(T, maxw)
        cmp/hi  r1,r11
        bf      1f
        mov     r1,r11
1:      mov.l   @(8,r14),r10            ! r10 = x
        mov.l   @(20,r14),r0
        tst     r0,r0
        bt      2f
        sub     r11,r1
        shar    r1
        add     r1,r10
2:      mov.l   @(32,r14),r4
        bsr     next_valid
        nop
        mov     r4,r9                   ! r9 = current char
        mov     #0,r8                   ! r8 = column in char
        mov     #0,r13                  ! r13 = DDA accumulator
        mov.l   r11,@(36,r14)           ! columns left
dt_col:
        ! glyph column pointer -> r7, advance -> r6, height -> r5
        mov.l   @(28,r14),r3
        mov.b   @r3,r5
        extu.b  r5,r5
        mov.b   @r9,r1
        extu.b  r1,r1
        add     #-32,r1
        shll2   r1
        add     r3,r1
        add     #4,r1
        mov.w   @r1,r7
        extu.w  r7,r7
        add     r3,r7
        add     r8,r7
        mov.b   @(2,r1),r0
        extu.b  r0,r6
        mov.l   @(12,r14),r4            ! r4 = y
dt_row:
        mov.b   @r7,r0
        extu.b  r0,r0
        mov.l   @(24,r14),r1
        tst     r1,r1
        bt      3f
        shlr2   r0
3:      tst     r0,r0
        bt      dt_next
        mov     r0,r2                   ! r2 = level
        mov.l   @(4,r14),r1
        mul.l   r1,r4
        sts     macl,r3
        mov     r10,r1
        shlr    r1
        add     r1,r3
        mov.l   @r14,r1
        add     r1,r3                   ! r3 = byte address
        mov.b   @r3,r1
        mov     r10,r0
        tst     #1,r0
        bf      4f
        shll2   r2
        shll2   r2
        mov     #15,r0
        bra     5f
        and     r0,r1
4:      mov     #-16,r0
        and     r0,r1
5:      or      r2,r1
        mov.b   r1,@r3
dt_next:
        add     r6,r7
        dt      r5
        bf/s    dt_row
        add     #1,r4
        ! next output column: step the source by T/out
        add     #1,r10
        add     r12,r13
6:      cmp/hs  r11,r13
        bf      8f
        sub     r11,r13
        add     #1,r8
        cmp/hs  r6,r8
        bf      6b
        mov     #0,r8
        mov     r9,r4
        bsr     next_valid
        add     #1,r4
        mov     r4,r9
        mov.b   @r9,r0
        tst     r0,r0
        bt      dt_done
        ! reload the new char's advance into r6
        mov.l   @(28,r14),r3
        extu.b  r0,r1
        add     #-32,r1
        shll2   r1
        add     r3,r1
        mov.b   @(6,r1),r0
        bra     6b
        extu.b  r0,r6
8:      mov.l   @(36,r14),r0
        dt      r0
        bf/s    dt_col
        mov.l   r0,@(36,r14)
dt_done:
        mov.l   @r15+,r14
        mov.l   @r15+,r13
        mov.l   @r15+,r12
        mov.l   @r15+,r11
        mov.l   @r15+,r10
        mov.l   @r15+,r9
        mov.l   @r15+,r8
        lds.l   @r15+,pr
        rts
        nop


        .align 2
par:    .space 40
saveS:  .space 12
saveG:  .space 12
kprw:   .space 95               ! KPRFONT.MDB ASCII widths, filled in by apply_names2.py from the disc
        .align 2
ascS:   .space 20
ascG:   .space 20
        .align 2
field_font: .incbin "field.fnt"
        .align 2
tab_font: .incbin "tab2.fnt"
        .align 2
buf:    .space 1024
