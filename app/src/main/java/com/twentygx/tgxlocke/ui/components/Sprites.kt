package com.twentygx.tgxlocke.ui.components

import android.content.res.AssetManager
import android.graphics.Bitmap
import android.graphics.BitmapFactory
import android.util.LruCache
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.layout.size
import androidx.compose.runtime.Composable
import androidx.compose.runtime.remember
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.FilterQuality
import androidx.compose.ui.graphics.ImageBitmap
import androidx.compose.ui.graphics.asImageBitmap
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.IntOffset
import androidx.compose.ui.unit.IntSize
import com.twentygx.tgxlocke.domain.model.Species
import kotlin.math.floor
import kotlin.math.max

/**
 * A decoded sprite cropped to its opaque pixels. The FRLG sprites sit in fixed frames
 * (64×64 front, 32×32 icon) with a lot of empty margin, so the crop is what lets a
 * sprite fill its token.
 */
class Sprite(val image: ImageBitmap, val crop: IntOffset, val cropSize: IntSize)

/**
 * Sprites from the bundled `data/` assets, decoded once and kept. The files are tiny
 * (4-bit indexed, a few hundred bytes), so decoding on first use in composition is
 * cheaper than a frame of placeholder. Used from composition, on the main thread.
 */
object SpriteCache {
    private val cache = object : LruCache<String, Sprite>(512) {}
    private val missing = mutableSetOf<String>()

    fun get(assets: AssetManager, path: String): Sprite? {
        cache.get(path)?.let { return it }
        if (path in missing) return null
        val bitmap = runCatching {
            assets.open(path).use { BitmapFactory.decodeStream(it, null, BitmapFactory.Options().apply { inScaled = false }) }
        }.getOrNull()
        if (bitmap == null) {
            missing += path
            return null
        }
        val (l, t, r, b) = bounds(bitmap)
        return Sprite(bitmap.asImageBitmap(), IntOffset(l, t), IntSize(r - l + 1, b - t + 1)).also { cache.put(path, it) }
    }

    /** left, top, right, bottom of the opaque pixels, inclusive; the whole frame when empty. */
    private fun bounds(b: Bitmap): IntArray {
        var l = b.width; var t = b.height; var r = -1; var btm = -1
        val px = IntArray(b.width * b.height).also { b.getPixels(it, 0, b.width, 0, 0, b.width, b.height) }
        for (y in 0 until b.height) for (x in 0 until b.width) {
            if (px[y * b.width + x] ushr 24 != 0) {
                if (x < l) l = x
                if (x > r) r = x
                if (y < t) t = y
                if (y > btm) btm = y
            }
        }
        return if (r < 0) intArrayOf(0, 0, b.width - 1, b.height - 1) else intArrayOf(l, t, r, btm)
    }
}

/** Which of a species' two sprites to draw. */
enum class SpriteKind { ICON, FRONT }

/** The sprite path for [kind], falling back to the other one. */
fun Species.spritePath(kind: SpriteKind): String? =
    if (kind == SpriteKind.FRONT) frontSprite ?: iconSprite else iconSprite ?: frontSprite

/**
 * A Pokémon sprite as pixel art: cropped to its opaque pixels, scaled by a whole number
 * with nearest-neighbour sampling so every source pixel stays square and sharp, and
 * centred in [size]. When no whole scale of 2 or more fits, it scales to fit, still
 * without smoothing. Draws nothing when the sprite is not bundled.
 */
@Composable
fun PokemonSprite(species: Species, size: Dp, modifier: Modifier = Modifier, kind: SpriteKind = SpriteKind.ICON, alpha: Float = 1f) {
    val assets = LocalContext.current.assets
    val path = species.spritePath(kind) ?: return
    val sprite = remember(path) { SpriteCache.get(assets, path) } ?: return
    Canvas(modifier.size(size)) {
        val box = this.size.minDimension
        val src = max(sprite.cropSize.width, sprite.cropSize.height).toFloat()
        val fit = box / src
        val scale = if (fit >= 2f) floor(fit) else fit
        val w = (sprite.cropSize.width * scale).toInt()
        val h = (sprite.cropSize.height * scale).toInt()
        drawImage(
            image = sprite.image,
            srcOffset = sprite.crop,
            srcSize = sprite.cropSize,
            dstOffset = IntOffset(((this.size.width - w) / 2f).toInt(), ((this.size.height - h) / 2f).toInt()),
            dstSize = IntSize(w, h),
            alpha = alpha,
            filterQuality = FilterQuality.None,
        )
    }
}
