// =============================================================================
// GUIDANCE, step 1a: constants and message words
// (from Claude; deleted when 1a passes. You write every line of code.)
// =============================================================================
// What this step does: the fixed numbers BLAKE3 uses, and turning one 64-byte
// block into the 16 words the compression function works on.
//
// TODO 1  A static class, Blake3Core. All of step 1 lives in here.
//
// TODO 2  The IV: 8 uint words. Same starting values as SHA-256.
//           6A09E667 BB67AE85 3C6EF372 A54FF53A
//           510E527F 9B05688C 1F83D9AB 5BE0CD19
//
// TODO 3  The message permutation: 16 indexes. You'll use it in 1c. After each
//         round, new message word i = old message word at index PERM[i].
//           2, 6, 3, 10, 7, 0, 4, 13, 1, 11, 12, 5, 9, 14, 15, 8
//
// TODO 4  The flags, as uint constants. Powers of two, combined with |.
//           CHUNK_START 1    CHUNK_END 2    PARENT 4    ROOT 8
//           KEYED_HASH 16    DERIVE_KEY_CONTEXT 32    DERIVE_KEY_MATERIAL 64
//
// TODO 5  A method: 0 to 64 bytes in, 16 uint words out.
//         Bytes 0-3 become word 0, bytes 4-7 word 1, and so on, little-endian:
//         byte 0 is the lowest 8 bits of word 0.
//         Fewer than 64 bytes? The missing bytes count as zeros.
//         API: BinaryPrimitives.ReadUInt32LittleEndian (System.Buffers.Binary).
//
// You pick the names, types and signatures. Check: see Program.cs.
// =============================================================================
