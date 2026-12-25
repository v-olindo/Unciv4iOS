package com.unciv.logic.files

import com.badlogic.gdx.files.FileHandle
import com.unciv.json.json
import java.io.ByteArrayInputStream
import java.io.ByteArrayOutputStream
import java.io.InputStream
import java.io.OutputStream
import java.util.zip.GZIPInputStream
import java.util.zip.GZIPOutputStream
import kotlin.io.encoding.Base64
import kotlin.io.encoding.ExperimentalEncodingApi
import kotlin.io.encoding.decodingWith
import kotlin.io.encoding.encodingWith

@OptIn(ExperimentalEncodingApi::class)
object FileConversions {
    /** Header and the two numbers at the end */
    private const val SMALLEST_GZIP = 18
    /** Deflate cannot do better */
    private const val MOST_COMPRESSION = 1032
    private const val MOST_AT_ONCE = 64L * 1024 * 1024

    fun zip(data: String): String {
        val bos = ByteArrayOutputStream()
        zippedOutputStream(bos).use { it.write(data.toByteArray(Charsets.UTF_8)) }
        return bos.toString(Charsets.UTF_8.name())
    }

    fun unzip(data: String): String {
        val zipped = ByteArrayInputStream(data.toByteArray(Charsets.UTF_8)).decodingWith(Base64.Default).readBytes()
        val bytes = readAll(GZIPInputStream(ByteArrayInputStream(zipped)), statedSize(zipped))
        return String(bytes, 0, bytes.size, Charsets.UTF_8)
    }

    /**
     *  How large the content of gzip data claims to be, or 0 if that cannot be true: the data may come from anywhere, so nobody should make an array
     *  of any size it names.
     */
    private fun statedSize(zipped: ByteArray): Int {
        if (zipped.size < SMALLEST_GZIP) return 0
        var size = 0
        for (i in 1..4) size = (size shl 8) or (zipped[zipped.size - i].toInt() and 0xFF)
        return if (size in 0..minOf(zipped.size.toLong() * MOST_COMPRESSION, MOST_AT_ONCE).toInt()) size else 0
    }

    /**
     *  Reads all of [input]. With the right [expectedSize] into one array. An array that grows is copied into larger ones again and again, and those of a
     *  late game take many MB, for which iOS then needs that much more room for good. With a wrong one it only takes longer.
     */
    private fun readAll(input: InputStream, expectedSize: Int): ByteArray = input.use {
        val bytes = ByteArray(expectedSize)
        var count = 0
        while (count < bytes.size) {
            val read = it.read(bytes, count, bytes.size - count)
            if (read < 0) return bytes.copyOf(count)
            count += read
        }
        // Also has it check the checksum at the end
        val next = it.read()
        if (next < 0) return bytes
        val all = ByteArrayOutputStream(maxOf(bytes.size * 2, 8192))
        all.write(bytes)
        all.write(next)
        it.copyTo(all)
        return all.toByteArray()
    }

    /** Wraps [output]: bytes written to the result are gzip-compressed, then base64-encoded into [output]. */
    private fun zippedOutputStream(output: OutputStream): OutputStream =
        GZIPOutputStream(output.encodingWith(Base64.Default))

    /** Wraps [input], which must contain base64-encoded gzip data: bytes read from the result are the decompressed original. */
    private fun unzippedInputStream(input: InputStream): InputStream =
        GZIPInputStream(input.decodingWith(Base64.Default))

    /** Plain base64 encoding, no gzip - e.g. for encoding a checksum digest as text. */
    fun encode(bytes: ByteArray): String = Base64.Default.encode(bytes)

    /** Reads [file] as JSON of [type], transparently gunzip+base64-decoding it if that's how it was saved -
     *  otherwise (or if that fails), falls back to reading it as plain JSON text. */
    fun <T> readJson(file: FileHandle, type: Class<T>): T? {
        return file.read().use { input ->
            val reader = try {
                unzippedInputStream(input).reader(Charsets.UTF_8)
            } catch (ex: Exception) {
                file.reader(Charsets.UTF_8.name())
            }
            reader.use { json().fromJson(type, it) }
        }
    }

    /** Writes [obj] as JSON to [file], gzip-compressing and base64-encoding it first if [zip] is true. */
    fun writeJson(file: FileHandle, obj: Any, zip: Boolean) {
        file.write(false).use { output ->
            val encoded = if (zip) zippedOutputStream(output) else output
            val serializer = json()
            // It writes in pieces of a few characters, and without a buffer an object is made for each of them
            serializer.setWriter(encoded.writer(Charsets.UTF_8).buffered())
            // Json.toJson closes quietly and can swallow the final buffered write/close error.
            // Publication must only happen after every byte (including the gzip footer) succeeds.
            serializer.writer.use { serializer.writeValue(obj) }
        }
    }
}
