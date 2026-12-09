// AGP 9 has built-in Kotlin, so there is no org.jetbrains.kotlin.android plugin here:
// applying it fails against the new DSL. The buildscript line raises the bundled KGP to
// the catalog's Kotlin, the documented way to pick a newer compiler.
buildscript {
    dependencies {
        classpath("org.jetbrains.kotlin:kotlin-gradle-plugin:${libs.versions.kotlin.get()}")
    }
}

plugins {
    alias(libs.plugins.android.application) apply false
    alias(libs.plugins.kotlin.compose) apply false
    alias(libs.plugins.kotlin.serialization) apply false
}
