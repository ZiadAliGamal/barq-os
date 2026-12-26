// One of the system's apps of our own, outside the Android tree: the computer's side of Barq Connect, or Barq Apps.
//   gradlew -p scripts/image/apps -Psrc=<folder of the app> assembleRelease     makes build/<package>/outputs/apk/release/app-release-unsigned.apk
// ANDROID_HOME has to have the android.jar that HiddenApi.java makes. The APK is unsigned; remaster.py signs it.
plugins {
    id("com.android.application") version "9.3.2"
    id("org.jetbrains.kotlin.plugin.compose") version "2.2.10"
}

val src: String = providers.gradleProperty("src").get()
val written = File("$src/AndroidManifest.xml").readText()
val app = Regex("""\spackage="([^"]*)"""").find(written)!!.groupValues[1]
layout.buildDirectory = layout.projectDirectory.dir("build/$app")

// Gradle wants the package name here (namespace) and not in the manifest.
val stripped = layout.buildDirectory.file("manifest/AndroidManifest.xml").get().asFile.apply {
    parentFile.mkdirs()
    writeText(written.replace(Regex("""\s+package="[^"]*""""), ""))
}

android {
    namespace = app
    compileSdk = 37
    defaultConfig {
        applicationId = app
        minSdk = 37
        targetSdk = 37
        versionCode = 37
        versionName = "17"
    }
    buildFeatures { compose = true }
    sourceSets.getByName("main") {
        manifest.srcFile(stripped)
        res.directories.apply { clear(); add("$src/res") }
        assets.directories.apply { clear(); add("$src/assets") }
        kotlin.directories.apply { clear(); add("$src/src") }
        java.directories.apply { clear(); add("$src/src") }
    }
    // testDebugUnitTest: what needs no Android.
    sourceSets.getByName("test") {
        kotlin.directories.apply { clear(); add("$src/tests") }
        java.directories.apply { clear(); add("$src/tests") }
    }
    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"))
        }
    }
    compileOptions { sourceCompatibility = JavaVersion.VERSION_21; targetCompatibility = JavaVersion.VERSION_21 }
    testOptions { unitTests.all { it.systemProperty("assets", "$src/assets") } }
    lint { checkReleaseBuilds = false; abortOnError = false }
}

dependencies {
    implementation(platform("androidx.compose:compose-bom:2025.12.01"))
    implementation("androidx.core:core:1.17.0")
    implementation("androidx.activity:activity-compose:1.12.2")
    implementation("androidx.lifecycle:lifecycle-runtime-compose:2.10.0")
    implementation("androidx.lifecycle:lifecycle-viewmodel-ktx:2.10.0")
    implementation("androidx.compose.ui:ui")
    implementation("androidx.compose.foundation:foundation")
    implementation("androidx.compose.material3:material3")
    implementation("androidx.compose.material:material-icons-extended")
    implementation("org.jetbrains.kotlinx:kotlinx-coroutines-android:1.10.2")
    // Whether a page stands beside the list of Settings.
    implementation("androidx.window:window:1.5.0")
    // Barq Connect's QR code, and the packed Ubuntu of Barq Apps.
    implementation("com.google.zxing:core:3.5.3")
    implementation("org.tukaani:xz:1.10")
    testImplementation("junit:junit:4.13.2")
}
