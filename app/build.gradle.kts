import org.gradle.api.file.FileSystemOperations
import javax.inject.Inject

plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.compose)
    alias(libs.plugins.kotlin.serialization)
}

android {
    namespace = "com.twentygx.tgxlocke"
    // 37: current AndroidX releases declare a minimum compileSdk of 37. targetSdk stays 36.
    compileSdk = 37
    compileSdkMinor = 1
    buildToolsVersion = "37.0.0"

    defaultConfig {
        applicationId = "com.twentygx.tgxlocke"
        minSdk = 26
        targetSdk = 36
        versionCode = 1
        versionName = "0.1.0"
    }

    buildFeatures {
        compose = true
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(
                getDefaultProguardFile("proguard-android-optimize.txt"),
                "proguard-rules.pro",
            )
        }
    }

    testOptions {
        unitTests {
            isReturnDefaultValues = true
            // Robolectric needs merged resources (fonts, themes) for the screenshot test.
            isIncludeAndroidResources = true
            all { test ->
                // The suite loads every game's data into one JVM; the default 512 MB heap runs out with a few dozen games.
                test.maxHeapSize = "2g"
                // ./gradlew :app:testDebugUnitTest -Pscreenshots writes PNGs to app/build/screenshots.
                test.systemProperty("tgx.screenshots", if (project.hasProperty("screenshots")) "on" else "")
                test.systemProperty("tgx.screenshotDir", layout.buildDirectory.dir("screenshots").get().asFile.absolutePath)
                // Unit tests read the real game data straight from the repo's data/ folder.
                test.systemProperty("tgx.dataDir", rootProject.file("data").absolutePath)
            }
        }
    }

    packaging {
        resources.excludes += setOf("/META-INF/{AL2.0,LGPL2.1}")
    }
}

/**
 * Copies the generated game data (docs/data-schema.md) into the APK's assets, keeping the
 * contract's paths: `games/<id>/…` and the `shared/<gen>/…` folders those games name.
 * data/ stays the only checked-in copy. Bundled games: `-Ptgx.games=leafgreen,firered`;
 * by default every game under data/games whose game.json says `"status":"complete"`.
 * A ROM hack brings its base games (`hack.base`, followed to the root).
 * `registry.json` (every game the app knows, for the New run picker) goes along.
 */
abstract class BundleGameData : DefaultTask() {
    @get:InputDirectory
    @get:PathSensitive(PathSensitivity.RELATIVE)
    abstract val dataDir: DirectoryProperty

    @get:Input
    abstract val games: ListProperty<String>

    @get:OutputDirectory
    abstract val outputDir: DirectoryProperty

    @get:Inject
    abstract val fs: FileSystemOperations

    @TaskAction
    fun bundle() {
        val root = dataDir.get().asFile
        // A ROM hack (docs/multi-gen.md) is patches over its base game: bundle the whole base chain.
        val ids = LinkedHashSet<String>()
        fun add(id: String, from: String?) {
            val file = root.resolve("games/$id/game.json")
            require(file.isFile) { "No generated data for game '$id' under $root/games" + (from?.let { " (the base of $it)" } ?: "") }
            if (!ids.add(id)) return
            val hack = (groovy.json.JsonSlurper().parse(file) as Map<*, *>)["hack"] as Map<*, *>?
            (hack?.get("base") as String?)?.let { add(it, id) }
        }
        games.get().forEach { add(it, null) }
        fs.sync {
            from(root) {
                ids.forEach { include("games/$it/**") }
                include("shared/**")
                include("registry.json")
            }
            into(outputDir)
        }
    }
}

val bundleGameData = tasks.register<BundleGameData>("bundleGameData") {
    dataDir.set(rootProject.layout.projectDirectory.dir("data"))
    games.set(
        providers.gradleProperty("tgx.games").map { p -> p.split(',').map(String::trim).filter(String::isNotEmpty) }.orElse(
            providers.provider {
                // game.json is generated with one key per line: `"status":"complete",`.
                rootProject.layout.projectDirectory.dir("data/games").asFile.listFiles().orEmpty().sortedBy { it.name }
                    .filter { it.resolve("game.json").takeIf { f -> f.isFile }?.readText()?.contains("\"status\":\"complete\"") == true }
                    .map { it.name }
            },
        ),
    )
    outputDir.set(layout.buildDirectory.dir("generated/gameData"))
}

androidComponents {
    onVariants { variant ->
        variant.sources.assets?.addGeneratedSourceDirectory(bundleGameData, BundleGameData::outputDir)
    }
}

// Not `android { kotlinOptions { } }`: that DSL does not exist in AGP 9.
kotlin {
    compilerOptions {
        jvmTarget.set(org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17)
    }
}

dependencies {
    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.activity.compose)
    implementation(libs.androidx.lifecycle.runtime.compose)
    implementation(libs.androidx.lifecycle.viewmodel.compose)
    implementation(libs.androidx.navigation.compose)
    implementation(libs.androidx.datastore)

    implementation(platform(libs.compose.bom))
    implementation(libs.compose.ui)
    implementation(libs.compose.ui.graphics)
    implementation(libs.compose.ui.text)
    implementation(libs.compose.ui.tooling.preview)
    implementation(libs.compose.foundation)
    implementation(libs.compose.animation)
    implementation(libs.compose.material3)
    implementation(libs.compose.material.icons.core)
    debugImplementation(libs.compose.ui.tooling)

    implementation(libs.kotlinx.serialization.json)
    implementation(libs.kotlinx.coroutines.android)

    testImplementation(libs.junit)
    testImplementation(libs.kotlinx.coroutines.test)
    testImplementation(libs.robolectric)
    testImplementation(libs.androidx.test.core)
    testImplementation(platform(libs.compose.bom))
    testImplementation(libs.compose.ui.test.junit4)
    debugImplementation(libs.compose.ui.test.manifest)
}
