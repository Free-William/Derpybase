	.text
	.file	"no-note.c"
	.functype	derpish (i32, i32, i32, i32, i32, i32) -> ()
	.section	.text.derpish,"",@
	.hidden	derpish                         # -- Begin function derpish
	.globl	derpish
	.type	derpish,@function
derpish:                                # @derpish
	.functype	derpish (i32, i32, i32, i32, i32, i32) -> ()
	.local  	i64, i64, i32, i64, i64, i32, i64, i64, i64, i64, v128, v128, v128, v128, v128, v128, v128, i64, v128, i64
# %bb.0:
	block   	
	local.get	2
	i32.const	1
	i32.lt_s
	br_if   	0                               # 0: down to label0
# %bb.1:
	local.get	2
	i32.const	-1
	i32.add 
	i32.const	6
	i32.shr_u
	i32.const	1
	i32.add 
	i64.extend_i32_u
	local.set	6
	local.get	2
	i64.extend_i32_u
	local.set	7
	local.get	0
	local.set	8
	i64.const	0
	local.set	9
	i64.const	0
	local.set	10
.LBB0_2:                                # =>This Loop Header: Depth=1
                                        #     Child Loop BB0_3 Depth 2
                                        #     Child Loop BB0_5 Depth 2
                                        #     Child Loop BB0_7 Depth 2
	loop    	                                # label1:
	local.get	1
	local.get	9
	i32.wrap_i64
	i32.const	3
	i32.shl 
	local.tee	11
	i32.add 
	i64.load	0
	local.tee	12
	i64.const	-1
	i64.const	-1
	local.get	7
	local.get	10
	i64.sub 
	local.tee	13
	i64.shl 
	i64.const	-1
	i64.xor 
	local.get	13
	i64.const	63
	i64.gt_s
	i64.select
	local.tee	14
	i64.and 
	local.set	15
	v128.const	0, 0
	local.set	16
	v128.const	0, 1
	local.set	17
	local.get	8
	local.set	2
	i64.const	0
	local.set	13
.LBB0_3:                                #   Parent Loop BB0_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	loop    	                                # label2:
	local.get	0
	local.get	13
	local.get	10
	i64.or  
	i32.wrap_i64
	i32.const	2
	i32.shl 
	i32.add 
	i32.const	8
	i32.add 
	v128.load64_zero	0:p2align=2
	v128.const	0, 0, 0, 0
	local.tee	18
	i32x4.eq
	local.get	19
	i8x16.shuffle	0, 1, 2, 3, 0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 3
	v128.const	1, 1
	local.tee	19
	v128.and
	local.tee	20
	i64x2.extract_lane	0
	local.get	17
	v128.const	2, 2
	local.tee	21
	i64x2.add
	local.tee	22
	i64x2.extract_lane	0
	i64.shl 
	i64x2.splat
	local.get	20
	i64x2.extract_lane	1
	local.get	22
	i64x2.extract_lane	1
	i64.shl 
	i64x2.replace_lane	1
	local.get	2
	v128.load64_zero	0:p2align=2
	local.get	18
	i32x4.eq
	local.get	19
	i8x16.shuffle	0, 1, 2, 3, 0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 3
	local.get	19
	v128.and
	local.tee	20
	i64x2.extract_lane	0
	local.get	17
	i64x2.extract_lane	0
	i64.shl 
	i64x2.splat
	local.get	20
	i64x2.extract_lane	1
	local.get	17
	i64x2.extract_lane	1
	i64.shl 
	i64x2.replace_lane	1
	local.get	16
	v128.or
	v128.or
	local.set	16
	local.get	2
	i32.const	16
	i32.add 
	local.set	2
	local.get	17
	v128.const	4, 4
	local.tee	20
	i64x2.add
	local.set	17
	local.get	13
	i64.const	4
	i64.add 
	local.tee	13
	i64.const	64
	i64.ne  
	br_if   	0                               # 0: up to label2
# %bb.4:                                #   in Loop: Header=BB0_2 Depth=1
	end_loop
	local.get	16
	local.get	16
	local.get	19
	i8x16.shuffle	8, 9, 10, 11, 12, 13, 14, 15, 0, 1, 2, 3, 4, 5, 6, 7
	v128.or
	i64x2.extract_lane	0
	local.get	12
	i64.const	-1
	i64.xor 
	local.tee	12
	i64.and 
	local.get	15
	i64.or  
	local.set	23
	v128.const	0, 0
	local.set	16
	v128.const	0, 1
	local.set	17
	i64.const	0
	local.set	13
	local.get	8
	local.set	2
.LBB0_5:                                #   Parent Loop BB0_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	loop    	                                # label3:
	local.get	0
	local.get	13
	local.get	10
	i64.or  
	i32.wrap_i64
	i32.const	2
	i32.shl 
	i32.add 
	i32.const	8
	i32.add 
	v128.load64_zero	0:p2align=2
	local.get	18
	i32x4.eq
	local.get	19
	i8x16.shuffle	0, 1, 2, 3, 0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 3
	local.get	19
	v128.and
	local.tee	22
	i64x2.extract_lane	0
	local.get	17
	local.get	21
	i64x2.add
	local.tee	24
	i64x2.extract_lane	0
	i64.shl 
	i64x2.splat
	local.get	22
	i64x2.extract_lane	1
	local.get	24
	i64x2.extract_lane	1
	i64.shl 
	i64x2.replace_lane	1
	local.get	2
	v128.load64_zero	0:p2align=2
	local.get	18
	i32x4.eq
	local.get	19
	i8x16.shuffle	0, 1, 2, 3, 0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 3
	local.get	19
	v128.and
	local.tee	22
	i64x2.extract_lane	0
	local.get	17
	i64x2.extract_lane	0
	i64.shl 
	i64x2.splat
	local.get	22
	i64x2.extract_lane	1
	local.get	17
	i64x2.extract_lane	1
	i64.shl 
	i64x2.replace_lane	1
	local.get	16
	v128.or
	v128.or
	local.set	16
	local.get	2
	i32.const	16
	i32.add 
	local.set	2
	local.get	17
	local.get	20
	i64x2.add
	local.set	17
	local.get	13
	i64.const	4
	i64.add 
	local.tee	13
	i64.const	64
	i64.ne  
	br_if   	0                               # 0: up to label3
# %bb.6:                                #   in Loop: Header=BB0_2 Depth=1
	end_loop
	local.get	16
	local.get	16
	local.get	19
	i8x16.shuffle	8, 9, 10, 11, 12, 13, 14, 15, 0, 1, 2, 3, 4, 5, 6, 7
	v128.or
	i64x2.extract_lane	0
	local.set	25
	v128.const	0, 0
	local.set	18
	v128.const	0, 1
	local.set	17
	i64.const	64
	local.set	13
	local.get	8
	local.set	2
.LBB0_7:                                #   Parent Loop BB0_2 Depth=1
                                        # =>  This Inner Loop Header: Depth=2
	loop    	                                # label4:
	local.get	2
	i32.const	8
	i32.add 
	v128.load64_zero	0:p2align=2
	v128.const	2, 2, 2, 2
	local.tee	16
	i32x4.lt_s
	local.get	19
	i8x16.shuffle	0, 1, 2, 3, 0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 3
	local.get	19
	v128.and
	local.tee	22
	i64x2.extract_lane	0
	local.get	17
	local.get	21
	i64x2.add
	local.tee	24
	i64x2.extract_lane	0
	i64.shl 
	i64x2.splat
	local.get	22
	i64x2.extract_lane	1
	local.get	24
	i64x2.extract_lane	1
	i64.shl 
	i64x2.replace_lane	1
	local.get	2
	v128.load64_zero	0:p2align=2
	local.get	16
	i32x4.lt_s
	local.get	19
	i8x16.shuffle	0, 1, 2, 3, 0, 1, 2, 3, 4, 5, 6, 7, 0, 1, 2, 3
	local.get	19
	v128.and
	local.tee	16
	i64x2.extract_lane	0
	local.get	17
	i64x2.extract_lane	0
	i64.shl 
	i64x2.splat
	local.get	16
	i64x2.extract_lane	1
	local.get	17
	i64x2.extract_lane	1
	i64.shl 
	i64x2.replace_lane	1
	local.get	18
	v128.or
	v128.or
	local.set	18
	local.get	2
	i32.const	16
	i32.add 
	local.set	2
	local.get	17
	local.get	20
	i64x2.add
	local.set	17
	local.get	13
	i64.const	-4
	i64.add 
	local.tee	13
	i64.const	0
	i64.ne  
	br_if   	0                               # 0: up to label4
# %bb.8:                                #   in Loop: Header=BB0_2 Depth=1
	end_loop
	local.get	4
	local.get	11
	i32.add 
	local.get	23
	local.get	14
	i64.and 
	i64.store	0
	local.get	3
	local.get	11
	i32.add 
	local.get	18
	local.get	18
	local.get	19
	i8x16.shuffle	8, 9, 10, 11, 12, 13, 14, 15, 0, 1, 2, 3, 4, 5, 6, 7
	v128.or
	i64x2.extract_lane	0
	local.get	15
	i64.and 
	local.get	25
	local.get	12
	i64.and 
	i64.or  
	local.get	14
	i64.and 
	i64.store	0
	local.get	8
	i32.const	256
	i32.add 
	local.set	8
	local.get	10
	i64.const	64
	i64.add 
	local.set	10
	local.get	9
	i64.const	1
	i64.add 
	local.tee	9
	local.get	6
	i64.ne  
	br_if   	0                               # 0: up to label1
.LBB0_9:
	end_loop
	end_block                               # label0:
                                        # fallthrough-return
	end_function
                                        # -- End function
	.ident	"Ubuntu clang version 18.1.3 (1ubuntu1)"
	.section	.custom_section.producers,"",@
	.int8	1
	.int8	12
	.ascii	"processed-by"
	.int8	1
	.int8	12
	.ascii	"Ubuntu clang"
	.int8	17
	.ascii	"18.1.3 (1ubuntu1)"
	.section	.text.derpish,"",@
	.section	.custom_section.target_features,"",@
	.int8	3
	.int8	43
	.int8	15
	.ascii	"mutable-globals"
	.int8	43
	.int8	8
	.ascii	"sign-ext"
	.int8	43
	.int8	7
	.ascii	"simd128"
	.section	.text.derpish,"",@
