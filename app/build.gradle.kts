import org.jetbrains.kotlin.gradle.dsl.JvmTarget

plugins {
    alias(libs.plugins.android.application)
    alias(libs.plugins.kotlin.compose)
}

android {
    namespace = "com.thehosts.selection"
    // SceneView 4.79.0 is compiled against API 37, so the app must be too.
    compileSdk = 37

    defaultConfig {
        applicationId = "com.thehosts.selection"
        minSdk = 26          // SceneView supports 24; 26 gives us adaptive fonts + better GLES3 coverage
        targetSdk = 36
        versionCode = 1
        versionName = "1.0.0"
    }

    buildTypes {
        release {
            isMinifyEnabled = true
            isShrinkResources = true
            proguardFiles(getDefaultProguardFile("proguard-android-optimize.txt"), "proguard-rules.pro")
        }
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_21
        targetCompatibility = JavaVersion.VERSION_21
    }

    buildFeatures {
        compose = true
    }

    androidResources {
        // Filament reads these straight from the APK with mmap — they must stay uncompressed.
        noCompress += listOf("filamat", "ktx", "glb", "hdr")
    }

    testOptions {
        unitTests.isReturnDefaultValues = true
    }
}

// AGP 9 built-in Kotlin: the JVM target lives in the top-level kotlin {} extension.
kotlin {
    compilerOptions {
        jvmTarget = JvmTarget.JVM_21
    }
}

dependencies {
    implementation(platform(libs.androidx.compose.bom))
    implementation(libs.androidx.compose.ui)
    implementation(libs.androidx.compose.ui.graphics)
    implementation(libs.androidx.compose.ui.tooling.preview)
    implementation(libs.androidx.compose.foundation)
    implementation(libs.androidx.compose.animation)
    implementation(libs.androidx.compose.material3)
    debugImplementation(libs.androidx.compose.ui.tooling)

    implementation(libs.androidx.core.ktx)
    implementation(libs.androidx.activity.compose)
    implementation(libs.androidx.lifecycle.runtime.compose)
    implementation(libs.androidx.lifecycle.viewmodel.compose)
    implementation(libs.kotlinx.coroutines.android)

    // 3D stage: SceneView (Filament PBR + gltfio + Compose DSL). Pulls Filament and kotlin-math.
    implementation(libs.sceneview)

    testImplementation(libs.junit)
    testImplementation(libs.kotlinx.coroutines.test)
}
