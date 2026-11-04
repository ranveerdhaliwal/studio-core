"""Pitch-preserving timing through the installed Rubber Band offline API."""

import ctypes as ct
import ctypes.util

import numpy as np


def warp(audio: np.ndarray, sample_rate: int, mapping: np.ndarray) -> np.ndarray:
    """Wrap the installed Rubber Band offline API; pitch ratio remains exactly 1."""
    library = ctypes.util.find_library("rubberband")
    if not library:
        raise RuntimeError("Existing Rubber Band library not found")
    rb = ct.CDLL(library)
    state_type, uint = ct.c_void_p, ct.c_uint
    float_ptr = ct.POINTER(ct.c_float)
    planar_ptr = ct.POINTER(float_ptr)
    signatures = {
        "new": ([uint, uint, ct.c_int, ct.c_double, ct.c_double], state_type),
        "delete": ([state_type], None),
        "set_expected_input_duration": ([state_type, uint], None),
        "set_max_process_size": ([state_type, uint], None),
        "set_key_frame_map": ([state_type, uint, ct.POINTER(uint), ct.POINTER(uint)], None),
        "study": ([state_type, planar_ptr, uint, ct.c_int], None),
        "process": ([state_type, planar_ptr, uint, ct.c_int], None),
        "available": ([state_type], ct.c_int),
        "retrieve": ([state_type, planar_ptr, uint], uint),
        "get_engine_version": ([state_type], ct.c_int),
    }
    for name, (args, result) in signatures.items():
        function = getattr(rb, "rubberband_" + name)
        function.argtypes, function.restype = args, result
    if audio.ndim != 2 or not np.all(np.isfinite(audio)):
        raise ValueError("Expected finite frames x channels audio")
    if mapping.ndim != 2 or mapping.shape[1] != 2 or len(mapping) < 2:
        raise ValueError("Expected at least two source/target anchor pairs")
    if not np.all(np.diff(mapping.astype("int64"), axis=0) > 0):
        raise ValueError("Source and target anchors must increase strictly")
    planar = np.ascontiguousarray(audio.T, dtype="float32")
    channels, frames = planar.shape
    # Finer engine, together stereo channels, formants preserved, no background thread.
    options = 0x20000000 | 0x10000000 | 0x01000000 | 0x02000000 | 0x00010000
    state = rb.rubberband_new(sample_rate, channels, options, float(mapping[-1, 1]) / frames, 1.0)
    if not state:
        raise RuntimeError("Rubber Band could not create a stretcher")
    pointers = float_ptr * channels

    def ptr(array: np.ndarray) -> ct.Array:
        return pointers(*(channel.ctypes.data_as(float_ptr) for channel in array))

    chunks = []
    try:
        if rb.rubberband_get_engine_version(state) != 3:
            raise RuntimeError("Finer Rubber Band engine unavailable")
        rb.rubberband_set_expected_input_duration(state, frames)
        rb.rubberband_set_max_process_size(state, 4096)
        # Endpoints are handled by the offline duration ratio. Explicit endpoint
        # keyframes produce zero-length intervals in Rubber Band 3.3's R3 engine.
        source = np.ascontiguousarray(mapping[1:-1, 0], dtype="uint32")
        target = np.ascontiguousarray(mapping[1:-1, 1], dtype="uint32")
        rb.rubberband_set_key_frame_map(
            state,
            len(source),
            source.ctypes.data_as(ct.POINTER(uint)),
            target.ctypes.data_as(ct.POINTER(uint)),
        )
        for operation in (rb.rubberband_study, rb.rubberband_process):
            for offset in range(0, frames, 4096):
                block = planar[:, offset : offset + 4096]
                operation(state, ptr(block), block.shape[1], int(offset + block.shape[1] == frames))
                if operation == rb.rubberband_process:
                    while (available := rb.rubberband_available(state)) > 0:
                        output = np.empty((channels, available), dtype="float32")
                        retrieved = rb.rubberband_retrieve(state, ptr(output), available)
                        if not retrieved:
                            raise RuntimeError("Rubber Band returned no available audio")
                        chunks.append(output[:, :retrieved].T.copy())
        result = np.concatenate(chunks)
        if abs(len(result) - int(mapping[-1, 1])) > 2:
            raise RuntimeError(f"Unexpected warped length: {len(result)} vs {mapping[-1, 1]}")
        return result
    finally:
        rb.rubberband_delete(state)
