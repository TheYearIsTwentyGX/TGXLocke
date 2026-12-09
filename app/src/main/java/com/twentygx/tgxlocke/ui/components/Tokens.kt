package com.twentygx.tgxlocke.ui.components

import androidx.compose.animation.core.Animatable
import androidx.compose.foundation.Canvas
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.LaunchedEffect
import androidx.compose.runtime.remember
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.drawBehind
import androidx.compose.ui.geometry.Offset
import androidx.compose.ui.geometry.Size
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.graphics.Path
import androidx.compose.ui.graphics.PathEffect
import androidx.compose.ui.graphics.StrokeCap
import androidx.compose.ui.graphics.drawscope.Stroke
import androidx.compose.ui.graphics.graphicsLayer
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.Dp
import androidx.compose.ui.unit.dp
import androidx.compose.ui.unit.sp
import com.twentygx.tgxlocke.domain.model.EncounterStatus
import com.twentygx.tgxlocke.domain.model.PokemonType
import com.twentygx.tgxlocke.domain.model.Species
import com.twentygx.tgxlocke.ui.theme.ArchivoCondensed
import com.twentygx.tgxlocke.ui.theme.Locke
import com.twentygx.tgxlocke.ui.theme.LocalReducedMotion
import com.twentygx.tgxlocke.ui.theme.LockeMotion
import com.twentygx.tgxlocke.ui.theme.LockeShapes
import com.twentygx.tgxlocke.ui.theme.color

/**
 * The species token: the species' sprite on a raised disc, ringed by its types (split
 * half and half for dual types). The ring keeps the types readable at a glance; the
 * sprite says which Pokémon. Under [SPRITE_FRONT_FROM] it draws the party icon, which
 * is made for small sizes; from there up, the front sprite. No species: a dashed ring.
 */
@Composable
fun DexToken(species: Species?, modifier: Modifier = Modifier, size: Dp = 40.dp, dimmed: Boolean = false) {
    val c = Locke.colors
    val alpha = if (dimmed) 0.38f else 1f
    val ring = (size * 0.075f).coerceIn(2.dp, 4.dp)
    Box(modifier.size(size).graphicsLayer { this.alpha = alpha }, contentAlignment = Alignment.Center) {
        Canvas(Modifier.size(size)) {
            if (species == null) {
                drawCircle(c.inkMuted, style = Stroke(width = 1.5.dp.toPx(), pathEffect = PathEffect.dashPathEffect(floatArrayOf(6f, 6f))))
            } else {
                val first = species.types.first().color(c.isDark)
                val second = species.types.getOrNull(1)?.color(c.isDark) ?: first
                drawArc(first, startAngle = 90f, sweepAngle = 180f, useCenter = true)
                drawArc(second, startAngle = 270f, sweepAngle = 180f, useCenter = true)
                drawCircle(c.surfaceRaised, radius = this.size.minDimension / 2f - ring.toPx())
            }
        }
        if (species == null) {
            Text("?", color = c.inkMuted, fontFamily = ArchivoCondensed, fontWeight = FontWeight(800), fontSize = (size.value * 0.32f).sp)
        } else {
            val kind = if (size >= SPRITE_FRONT_FROM) SpriteKind.FRONT else SpriteKind.ICON
            // The box overlaps the ring by a quarter of its width: sprites are irregular, so only a
            // corner ever reaches it, and small tokens get a whole extra scale step.
            PokemonSprite(species, size - ring * 1.5f, kind = kind)
        }
    }
}

/** Tokens this size and larger draw the front sprite instead of the party icon. */
val SPRITE_FRONT_FROM: Dp = 48.dp

/**
 * A stop on the route line. Its shape carries the encounter state, so the line reads
 * without colour: hollow = open, ring with a dot = planned, filled = have it,
 * slashed = missed, crossed = dead, barred = released.
 */
@Composable
fun StatusNode(
    status: EncounterStatus?,
    planned: Boolean,
    modifier: Modifier = Modifier,
    size: Dp = 22.dp,
    stamp: Boolean = false,
    onStamped: () -> Unit = {},
) {
    val c = Locke.colors
    val reduced = LocalReducedMotion.current
    val scale = remember { Animatable(1f) }
    LaunchedEffect(stamp) {
        if (stamp) {
            if (!reduced) {
                scale.snapTo(0.2f)
                scale.animateTo(1f, LockeMotion.stamp())
            }
            onStamped()
        }
    }
    val color = c.status(status)
    Canvas(modifier.size(size).graphicsLayer { scaleX = scale.value; scaleY = scale.value }) {
        val r = this.size.minDimension / 2f
        val stroke = 2.5.dp.toPx()
        when {
            status == null && !planned -> {
                drawCircle(c.ground, r)
                drawCircle(c.inkMuted, r - stroke / 2, style = Stroke(stroke))
            }
            status == null -> {
                drawCircle(c.ground, r)
                drawCircle(c.ink, r - stroke / 2, style = Stroke(stroke))
                drawCircle(c.ink, r * 0.32f)
            }
            status == EncounterStatus.MISSED -> {
                drawCircle(c.ground, r)
                drawCircle(color, r - stroke / 2, style = Stroke(stroke))
                drawLine(color, Offset(r * 0.45f, r * 1.55f), Offset(r * 1.55f, r * 0.45f), stroke, StrokeCap.Round)
            }
            status == EncounterStatus.DEAD -> {
                drawCircle(color, r)
                val a = r * 0.55f
                val b = r * 1.45f
                drawLine(c.onBerry, Offset(a, a), Offset(b, b), stroke, StrokeCap.Round)
                drawLine(c.onBerry, Offset(a, b), Offset(b, a), stroke, StrokeCap.Round)
            }
            status == EncounterStatus.TRASH -> {
                drawCircle(color, r)
                drawLine(c.ground, Offset(r * 0.5f, r), Offset(r * 1.5f, r), stroke, StrokeCap.Round)
            }
            status == EncounterStatus.SHINY -> {
                drawCircle(color, r)
                drawPath(sparkle(Offset(r, r), r * 0.62f), c.ground)
            }
            else -> drawCircle(color, r)
        }
    }
}

private fun sparkle(center: Offset, radius: Float): Path = Path().apply {
    val inner = radius * 0.28f
    moveTo(center.x, center.y - radius)
    lineTo(center.x + inner, center.y - inner)
    lineTo(center.x + radius, center.y)
    lineTo(center.x + inner, center.y + inner)
    lineTo(center.x, center.y + radius)
    lineTo(center.x - inner, center.y + inner)
    lineTo(center.x - radius, center.y)
    lineTo(center.x - inner, center.y - inner)
    close()
}

/** Status as text with its node colour; "Planned" when a species is set without a status. */
@Composable
fun StatusLabel(status: EncounterStatus?, planned: Boolean, modifier: Modifier = Modifier) {
    val c = Locke.colors
    val text = status?.label ?: if (planned) "Planned" else "Not yet"
    val color = when (status) {
        EncounterStatus.SHINY -> c.goldInk
        null -> if (planned) c.ink else c.inkMuted
        else -> c.status(status)
    }
    Text(text, modifier = modifier, style = MaterialTheme.typography.labelMedium, color = color)
}

@Composable
fun TypeChip(type: PokemonType, modifier: Modifier = Modifier) {
    val c = Locke.colors
    val tc = type.color(c.isDark)
    Row(
        modifier
            .clip(LockeShapes.chip)
            .background(tc.copy(alpha = if (c.isDark) 0.22f else 0.14f))
            .padding(horizontal = 8.dp, vertical = 3.dp),
        verticalAlignment = Alignment.CenterVertically,
        horizontalArrangement = Arrangement.spacedBy(5.dp),
    ) {
        Canvas(Modifier.size(7.dp)) { drawCircle(tc) }
        Text(type.label, style = MaterialTheme.typography.labelSmall, color = c.ink)
    }
}

/** The boss stop marker: a capsule carrying the level cap. */
@Composable
fun CapCapsule(level: Int, emphasis: CapsuleEmphasis, modifier: Modifier = Modifier) {
    val c = Locke.colors
    val (bg, fg) = when (emphasis) {
        CapsuleEmphasis.NEXT -> c.gold to Color(0xFF2A1E00)
        CapsuleEmphasis.BEATEN -> c.leafSoft to c.ink
        CapsuleEmphasis.UPCOMING -> c.lineStrong to c.ground
    }
    Box(
        modifier
            .clip(LockeShapes.chip)
            .background(bg)
            .padding(horizontal = 9.dp, vertical = 2.dp),
        contentAlignment = Alignment.Center,
    ) {
        Text("$level", color = fg, fontFamily = ArchivoCondensed, fontWeight = FontWeight(800), fontSize = 18.sp)
    }
}

enum class CapsuleEmphasis { NEXT, UPCOMING, BEATEN }

/** Draws the route line through a row: [top]/[bottom] say whether the line continues. */
fun Modifier.routeLine(
    color: Color,
    travelledColor: Color,
    x: Dp,
    top: Boolean,
    bottom: Boolean,
    topTravelled: Boolean,
    bottomTravelled: Boolean,
    width: Dp = 4.dp,
): Modifier = drawBehind {
    val cx = x.toPx()
    val w = width.toPx()
    val mid = size.height / 2f
    if (top) drawRect(if (topTravelled) travelledColor else color, Offset(cx - w / 2, 0f), Size(w, mid))
    if (bottom) drawRect(if (bottomTravelled) travelledColor else color, Offset(cx - w / 2, mid), Size(w, size.height - mid))
}
