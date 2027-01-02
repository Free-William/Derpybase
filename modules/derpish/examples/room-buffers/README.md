# Room preparation and booking windows

Use booking_preview.prepared with the proposed booking-grid and room-buffers rows. Supply validated diaries, unique nonblank room names and an explicit context table like context.csv. Each required key and room needs exactly one nonnegative integer minute value. Blank room names identify global notice and horizon offsets. The Python adapter checks these rows and binds them to the program inputs.

The Derpish program merges adjoining room intervals before trimming setup and cleanup. Only visitors' time in the meeting counts against their diaries. Starts must be at or after now plus notice and strictly before now plus horizon. Run python3 modules/derpish/test_b35_booking_context.py from the root.
