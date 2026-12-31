#pragma once

#include <maxmod9.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "common/twlmenusettings.h"

// Loops a theme's WAV file (16-bit mono PCM, 44-byte header) from memory, so
// that nothing has to read the SD card while the music plays.
class ThemeLoop
{
  public:
    // Returns false, leaving the built-in music to play, if the file can't be used
    bool start(const char *path)
    {
        FILE *file = fopen(path, "rb");
        if (!file) return false;

        u8 header[44];
        u32 rate = 0, bytes = 0;
        if (fread(header, 1, sizeof(header), file) == sizeof(header)
            && !memcmp(header, "RIFF", 4) && !memcmp(header + 36, "data", 4)
            && header[20] == 1 && header[22] == 1 && header[34] == 16) {
            memcpy(&rate, header + 24, 4);
            memcpy(&bytes, header + 40, 4);
        }
        if (rate && bytes >= 2 && bytes <= 0x200000) {
            data() = (s16 *)malloc(bytes);
            if (data()) length() = fread(data(), 2, bytes / 2, file);
        }
        fclose(file);
        if (!data() || !length()) {
            stop();
            return false;
        }
        position() = 0;

        mm_stream stream = {};
        stream.sampling_rate = rate;
        stream.buffer_length = 0x1000;
        stream.callback = fill;
        stream.format = MM_STREAM_16BIT_MONO;
        stream.timer = MM_TIMER0;
        stream.manual = false;
        mmStreamOpen(&stream);
        open = true;
        return true;
    }

    bool playing() const { return open; }

    void stop()
    {
        if (open) mmStreamClose();
        open = false;
        free(data());
        data() = NULL;
        length() = 0;
    }

  private:
    static s16 *&data() { static s16 *value = NULL; return value; }
    static u32 &length() { static u32 value = 0; return value; }
    static u32 &position() { static u32 value = 0; return value; }

    static mm_word fill(mm_word count, mm_addr dest, mm_stream_formats format)
    {
        s16 *out = (s16 *)dest;
        for (mm_word i = 0; i < count; i++) {
            out[i] = data()[position()];
            if (++position() >= length()) position() = 0;
        }
        return count;
    }

    bool open = false;
};
