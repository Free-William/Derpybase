	.text
	.attribute	4, 16
	.attribute	5, "rv64i2p1_m2p0_a2p1_f2p2_d2p2_c2p0_v1p0_zicsr2p0_zifencei2p0_zve32f1p0_zve32x1p0_zve64d1p0_zve64f1p0_zve64x1p0_zvl128b1p0_zvl32b1p0_zvl64b1p0"
	.file	"k.c"
	.globl	derpish                         # -- Begin function derpish
	.p2align	1
	.type	derpish,@function
derpish:                                # @derpish
# %bb.0:
	blez	a2, .LBB0_11
# %bb.1:
	addi	sp, sp, -80
	sd	s0, 72(sp)                      # 8-byte Folded Spill
	sd	s1, 64(sp)                      # 8-byte Folded Spill
	sd	s2, 56(sp)                      # 8-byte Folded Spill
	sd	s3, 48(sp)                      # 8-byte Folded Spill
	sd	s4, 40(sp)                      # 8-byte Folded Spill
	sd	s5, 32(sp)                      # 8-byte Folded Spill
	sd	s6, 24(sp)                      # 8-byte Folded Spill
	sd	s7, 16(sp)                      # 8-byte Folded Spill
	sd	s8, 8(sp)                       # 8-byte Folded Spill
	li	a7, 0
	li	s0, 0
	addi	a5, a2, -1
	srli	a6, a5, 6
	csrr	t2, vlenb
	srli	t0, t2, 3
	li	a5, 126
	mul	a5, t0, a5
	andi	t1, a5, 64
	srli	s3, t2, 2
	li	t3, -1
	li	t4, 32
	li	t5, 64
	vsetvli	a5, zero, e64, m2, ta, ma
	vid.v	v8
	vmv.v.i	v10, 0
	mv	t6, a0
	j	.LBB0_3
.LBB0_2:                                #   in Loop: Header=BB0_3 Depth=1
	sub	a5, a2, a7
	sll	s0, t3, a5
	not	s4, s0
	slti	s5, a5, 64
	slli	s7, s2, 3
	add	s0, a1, s7
	ld	s6, 0(s0)
	addi	s5, s5, -1
	or	s0, s5, s4
	and	s1, s8, s0
	and	s1, s6, s1
	add	a5, a4, s7
	sd	s0, 0(a5)
	add	s7, s7, a3
	sd	s1, 0(s7)
	addi	s0, s2, 1
	addi	a7, a7, 64
	addi	t6, t6, 256
	beq	s2, a6, .LBB0_10
.LBB0_3:                                # =>This Loop Header: Depth=1
                                        #     Child Loop BB0_6 Depth 2
                                        #     Child Loop BB0_9 Depth 2
	mv	s2, s0
	bgeu	t4, t0, .LBB0_5
# %bb.4:                                #   in Loop: Header=BB0_3 Depth=1
	li	s0, 0
	li	s8, 0
	j	.LBB0_8
.LBB0_5:                                #   in Loop: Header=BB0_3 Depth=1
	mv	s0, t1
	mv	s1, t6
	vmv2r.v	v14, v8
	vmv2r.v	v12, v10
.LBB0_6:                                #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	vl1re32.v	v16, (s1)
	vsetvli	zero, zero, e32, m1, ta, ma
	vadd.vi	v16, v16, -1
	vmsleu.vi	v0, v16, 1
	vsetvli	zero, zero, e64, m2, ta, ma
	vmerge.vim	v16, v10, 1, v0
	vsll.vv	v16, v16, v14
	vor.vv	v12, v16, v12
	vadd.vx	v14, v14, s3
	sub	s0, s0, s3
	add	s1, s1, t2
	bnez	s0, .LBB0_6
# %bb.7:                                #   in Loop: Header=BB0_3 Depth=1
	vredor.vs	v12, v12, v12
	vmv.x.s	s8, v12
	mv	s0, t1
	bnez	t1, .LBB0_2
.LBB0_8:                                #   in Loop: Header=BB0_3 Depth=1
	add	a5, s0, a7
	slli	a5, a5, 2
	add	a5, a5, a0
.LBB0_9:                                #   Parent Loop BB0_3 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	lw	s1, 0(a5)
	addiw	s1, s1, -1
	sltiu	s1, s1, 2
	sll	s1, s1, s0
	or	s8, s1, s8
	addi	s0, s0, 1
	addi	a5, a5, 4
	bne	s0, t5, .LBB0_9
	j	.LBB0_2
.LBB0_10:
	ld	s0, 72(sp)                      # 8-byte Folded Reload
	ld	s1, 64(sp)                      # 8-byte Folded Reload
	ld	s2, 56(sp)                      # 8-byte Folded Reload
	ld	s3, 48(sp)                      # 8-byte Folded Reload
	ld	s4, 40(sp)                      # 8-byte Folded Reload
	ld	s5, 32(sp)                      # 8-byte Folded Reload
	ld	s6, 24(sp)                      # 8-byte Folded Reload
	ld	s7, 16(sp)                      # 8-byte Folded Reload
	ld	s8, 8(sp)                       # 8-byte Folded Reload
	addi	sp, sp, 80
.LBB0_11:
	ret
.Lfunc_end0:
	.size	derpish, .Lfunc_end0-derpish
                                        # -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	".note.GNU-stack","",@progbits
	.addrsig
