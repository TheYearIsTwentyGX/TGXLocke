package com.twentygx.tgxlocke.ui.theme

import androidx.compose.material3.Typography
import androidx.compose.ui.text.ExperimentalTextApi
import androidx.compose.ui.text.TextStyle
import androidx.compose.ui.text.font.Font
import androidx.compose.ui.text.font.FontFamily
import androidx.compose.ui.text.font.FontVariation
import androidx.compose.ui.text.font.FontWeight
import androidx.compose.ui.unit.em
import androidx.compose.ui.unit.sp
import com.twentygx.tgxlocke.R

/**
 * One typeface, Archivo (variable: weight 100–900, width 62–125), used at three widths
 * the way route signage is: wide for place names, normal for reading, condensed for
 * numbers that must be big without being wide. See docs/design.md, "Type".
 */
@OptIn(ExperimentalTextApi::class)
private fun archivo(weight: Int, width: Float) = Font(
    R.font.archivo,
    weight = FontWeight(weight),
    variationSettings = FontVariation.Settings(FontVariation.weight(weight), FontVariation.width(width)),
)

/** Reading text: width 100. */
val ArchivoText = FontFamily(archivo(400, 100f), archivo(500, 100f), archivo(600, 100f), archivo(700, 100f))

/** Place names and screen titles: semi-expanded, like a road sign. */
val ArchivoWide = FontFamily(archivo(600, 118f), archivo(700, 118f), archivo(800, 118f))

/** Big numerals (level caps, levels, counts): extra-condensed and heavy. */
val ArchivoCondensed = FontFamily(archivo(600, 62f), archivo(800, 62f), archivo(900, 62f))

/** Small labels: semi-condensed so they stay short in sentence case. */
val ArchivoNarrow = FontFamily(archivo(500, 85f), archivo(600, 85f), archivo(700, 85f))

private const val TabularFigures = "tnum"

val LockeTypography = Typography(
    // Display: the level cap numeral and other hero numbers.
    displayLarge = TextStyle(fontFamily = ArchivoCondensed, fontWeight = FontWeight(900), fontSize = 88.sp, lineHeight = 80.sp, letterSpacing = (-0.02).em, fontFeatureSettings = TabularFigures),
    displayMedium = TextStyle(fontFamily = ArchivoCondensed, fontWeight = FontWeight(900), fontSize = 56.sp, lineHeight = 52.sp, letterSpacing = (-0.01).em, fontFeatureSettings = TabularFigures),
    displaySmall = TextStyle(fontFamily = ArchivoCondensed, fontWeight = FontWeight(800), fontSize = 36.sp, lineHeight = 36.sp, fontFeatureSettings = TabularFigures),
    // Headlines: wide signage.
    headlineLarge = TextStyle(fontFamily = ArchivoWide, fontWeight = FontWeight(800), fontSize = 30.sp, lineHeight = 34.sp, letterSpacing = (-0.01).em),
    headlineMedium = TextStyle(fontFamily = ArchivoWide, fontWeight = FontWeight(700), fontSize = 24.sp, lineHeight = 28.sp),
    headlineSmall = TextStyle(fontFamily = ArchivoWide, fontWeight = FontWeight(700), fontSize = 20.sp, lineHeight = 24.sp),
    // Titles: place names on the line, Pokémon names.
    titleLarge = TextStyle(fontFamily = ArchivoWide, fontWeight = FontWeight(700), fontSize = 19.sp, lineHeight = 24.sp),
    titleMedium = TextStyle(fontFamily = ArchivoWide, fontWeight = FontWeight(600), fontSize = 16.sp, lineHeight = 20.sp),
    titleSmall = TextStyle(fontFamily = ArchivoText, fontWeight = FontWeight(600), fontSize = 14.sp, lineHeight = 18.sp),
    // Body.
    bodyLarge = TextStyle(fontFamily = ArchivoText, fontWeight = FontWeight(400), fontSize = 16.sp, lineHeight = 24.sp),
    bodyMedium = TextStyle(fontFamily = ArchivoText, fontWeight = FontWeight(400), fontSize = 14.sp, lineHeight = 20.sp),
    bodySmall = TextStyle(fontFamily = ArchivoText, fontWeight = FontWeight(400), fontSize = 12.sp, lineHeight = 16.sp),
    // Labels: chips, buttons, metadata. Sentence case, never all caps.
    labelLarge = TextStyle(fontFamily = ArchivoNarrow, fontWeight = FontWeight(700), fontSize = 15.sp, lineHeight = 18.sp),
    labelMedium = TextStyle(fontFamily = ArchivoNarrow, fontWeight = FontWeight(600), fontSize = 13.sp, lineHeight = 16.sp, fontFeatureSettings = TabularFigures),
    labelSmall = TextStyle(fontFamily = ArchivoNarrow, fontWeight = FontWeight(600), fontSize = 11.sp, lineHeight = 14.sp, fontFeatureSettings = TabularFigures),
)
