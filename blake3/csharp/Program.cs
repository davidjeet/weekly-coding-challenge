// =============================================================================
// GUIDANCE, step 1a: a throwaway check for Blake3Core
// (from Claude; deleted when 1a passes. Step 1e replaces this with the real CLI.)
// =============================================================================
// TODO  Replace the Hello World line below with a quick test:
//         1. A 64-byte array holding 0, 1, 2, ... 63.
//         2. Turn it into 16 words with your Blake3Core method.
//         3. Print the words in hex, 8 digits each, 4 per line. ($"{w:x8}")
//
// Run, from the blake3 folder:   dotnet run --project csharp
//
// Expect the "message words" checkpoint (plan.html, step 1, "Debugging"):
//         03020100 07060504 0b0a0908 0f0e0d0c
//         13121110 17161514 1b1a1918 1f1e1d1c
//         23222120 27262524 2b2a2928 2f2e2d2c
//         33323130 37363534 3b3a3938 3f3e3d3c
//
// Then try only the first 5 bytes (0 to 4), to test the zero padding:
//         03020100 00000004, then 14 words of 00000000
//
// Both match? Say "done".
// =============================================================================
Console.WriteLine("Hello, World!");
