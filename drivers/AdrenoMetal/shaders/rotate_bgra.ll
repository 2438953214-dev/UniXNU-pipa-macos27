; SPDX-License-Identifier: MIT
; 90-degree transpose of a BGRA8 landscape frame onto the portrait scanout, for the GPU hand-off (GpuScanoutPresenter.h):
; pipa-landscape makes the render server draw a frame of the panel's swapped axes (NativeLegacyDisplay's getDisplayDimensions),
; and the GPU rotates each one as it presents it. Hand-written AIR (the tablet has no Metal compiler), assembled with llvm-as
; into RotateKernelAir.h by tools/embed-air.py and loaded through native_bridge_metal_library_with_air.
; One thread a target pixel, a pure transpose (no filtering; the render size is the panel's axes swapped):
;   params[0] source width, [1] source height, [2] source row in words, [3] target width, [4] target height, [5] target row in words,
;   [6] direction: 1 the transpose (the scanout's column x reads the frame's column x, its row y the frame's row y), 2 the same
;   transpose turned 180 degrees; [7] unused.
target datalayout = "e-p:64:64:64-i1:8:8-i8:8:8-i16:16:16-i32:32:32-i64:64:64-f32:32:32-f64:64:64-v16:16:16-v24:32:32-v32:32:32-v48:64:64-v64:64:64-v96:128:128-v128:128:128-v192:256:256-v256:256:256-v512:512:512-v1024:1024:1024-n8:16:32"
target triple = "air64_v28-apple-macosx26.0.0"

define void @rotate_bgra(ptr addrspace(1) noundef readonly "air-buffer-no-alias" %source, ptr addrspace(1) noundef "air-buffer-no-alias" %target, ptr addrspace(2) noundef readonly align 4 "air-buffer-no-alias" %params, <2 x i32> noundef %position) local_unnamed_addr #0 {
entry:
  %x = extractelement <2 x i32> %position, i64 0
  %y = extractelement <2 x i32> %position, i64 1
  %p3 = getelementptr inbounds i32, ptr addrspace(2) %params, i64 3
  %target_width = load i32, ptr addrspace(2) %p3, align 4
  %p4 = getelementptr inbounds i32, ptr addrspace(2) %params, i64 4
  %target_height = load i32, ptr addrspace(2) %p4, align 4
  %in_x = icmp ult i32 %x, %target_width
  %in_y = icmp ult i32 %y, %target_height
  %inside = and i1 %in_x, %in_y
  br i1 %inside, label %body, label %done

body:
  %source_width = load i32, ptr addrspace(2) %params, align 4
  %p1 = getelementptr inbounds i32, ptr addrspace(2) %params, i64 1
  %source_height = load i32, ptr addrspace(2) %p1, align 4
  %p2 = getelementptr inbounds i32, ptr addrspace(2) %params, i64 2
  %source_row = load i32, ptr addrspace(2) %p2, align 4
  %p5 = getelementptr inbounds i32, ptr addrspace(2) %params, i64 5
  %target_row = load i32, ptr addrspace(2) %p5, align 4
  %p6 = getelementptr inbounds i32, ptr addrspace(2) %params, i64 6
  %direction = load i32, ptr addrspace(2) %p6, align 4

  ; the source texel of this scanout pixel, in 32 bits (the Adreno has no 64-bit multiply), widened once for the address
  %is_two = icmp eq i32 %direction, 2
  %last_row = sub i32 %source_height, 1
  %dir2_row = sub i32 %last_row, %x
  %last_col = sub i32 %source_width, 1
  %dir2_col = sub i32 %last_col, %y
  %src_row = select i1 %is_two, i32 %dir2_row, i32 %x
  %src_col = select i1 %is_two, i32 %dir2_col, i32 %y
  %j = mul nuw i32 %src_row, %source_row
  %k = add nuw i32 %j, %src_col
  %i = zext i32 %k to i64
  %from = getelementptr inbounds i32, ptr addrspace(1) %source, i64 %i
  %pixel = load i32, ptr addrspace(1) %from, align 4
  %trow = mul nuw i32 %y, %target_row
  %tj = add nuw i32 %trow, %x
  %ti = zext i32 %tj to i64
  %out = getelementptr inbounds i32, ptr addrspace(1) %target, i64 %ti
  store i32 %pixel, ptr addrspace(1) %out, align 4
  br label %done

done:
  ret void
}

attributes #0 = { mustprogress nounwind willreturn "frame-pointer"="all" "min-legal-vector-width"="128" "no-builtins" "stack-protector-buffer-size"="8" }

!llvm.module.flags = !{!0, !1, !2, !3, !4, !5, !6, !7, !8}
!air.kernel = !{!9}
!air.compile_options = !{!16, !17}
!llvm.ident = !{!18}
!air.version = !{!19}
!air.language_version = !{!20}

!0 = !{i32 2, !"SDK Version", [2 x i32] [i32 27, i32 0]}
!1 = !{i32 1, !"wchar_size", i32 4}
!2 = !{i32 7, !"frame-pointer", i32 2}
!3 = !{i32 7, !"air.max_device_buffers", i32 31}
!4 = !{i32 7, !"air.max_constant_buffers", i32 31}
!5 = !{i32 7, !"air.max_threadgroup_buffers", i32 31}
!6 = !{i32 7, !"air.max_textures", i32 128}
!7 = !{i32 7, !"air.max_read_write_textures", i32 8}
!8 = !{i32 7, !"air.max_samplers", i32 16}
!9 = !{ptr @rotate_bgra, !10, !11}
!10 = !{}
!11 = !{!12, !13, !14, !15}
!12 = !{i32 0, !"air.buffer", !"air.location_index", i32 0, i32 1, !"air.read", !"air.address_space", i32 1, !"air.arg_type_size", i32 4, !"air.arg_type_align_size", i32 4, !"air.arg_type_name", !"uint", !"air.arg_name", !"source"}
!13 = !{i32 1, !"air.buffer", !"air.location_index", i32 1, i32 1, !"air.read_write", !"air.address_space", i32 1, !"air.arg_type_size", i32 4, !"air.arg_type_align_size", i32 4, !"air.arg_type_name", !"uint", !"air.arg_name", !"target"}
!14 = !{i32 2, !"air.buffer", !"air.location_index", i32 2, i32 1, !"air.read", !"air.address_space", i32 2, !"air.arg_type_size", i32 4, !"air.arg_type_align_size", i32 4, !"air.arg_type_name", !"uint", !"air.arg_name", !"params"}
!15 = !{i32 3, !"air.thread_position_in_grid", !"air.arg_type_name", !"uint2", !"air.arg_name", !"position"}
!16 = !{!"air.compile.denorms_disable"}
!17 = !{!"air.compile.fast_math_enable"}
!18 = !{!"hand-written AIR (UniXNU-pipa NativeMetal shaders/rotate_bgra.ll)"}
!19 = !{i32 2, i32 8, i32 0}
!20 = !{!"Metal", i32 4, i32 0, i32 0}
