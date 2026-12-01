import java.util.Properties
import java.io.FileInputStream

plugins {
    id("com.android.application")
    id("dev.flutter.flutter-gradle-plugin")
}

val keystoreProperties = Properties()
val keystorePropertiesFilePath = System.getenv("ANDROID_KEYSTORE_PROPERTIES")
    ?: (project.findProperty("androidKeystoreProperties") as String?)
val keystorePropertiesFile = keystorePropertiesFilePath?.let { file(it) }
if (keystorePropertiesFile?.exists() == true) {
    keystoreProperties.load(FileInputStream(keystorePropertiesFile))
}

fun signingValue(name: String, propName: String): String? {
    return System.getenv(name) ?: keystoreProperties.getProperty(propName)
}

android {
    namespace = "com.nakshai.nakshai_mobile"
    compileSdk = flutter.compileSdkVersion
    ndkVersion = flutter.ndkVersion

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    defaultConfig {
        applicationId = "com.nakshai.nakshai_mobile"
        minSdk = flutter.minSdkVersion
        targetSdk = flutter.targetSdkVersion
        versionCode = flutter.versionCode
        versionName = flutter.versionName
    }

    signingConfigs {
        create("release") {
            val storeFilePath = signingValue("ANDROID_KEYSTORE_PATH", "storeFile")
            val storePasswordValue = signingValue("ANDROID_KEYSTORE_PASSWORD", "storePassword")
            val keyAliasValue = signingValue("ANDROID_KEY_ALIAS", "keyAlias")
            val keyPasswordValue = signingValue("ANDROID_KEY_PASSWORD", "keyPassword")

            if (!storeFilePath.isNullOrBlank() && !storePasswordValue.isNullOrBlank() && !keyAliasValue.isNullOrBlank() && !keyPasswordValue.isNullOrBlank()) {
                storeFile = file(storeFilePath)
                storePassword = storePasswordValue
                keyAlias = keyAliasValue
                keyPassword = keyPasswordValue
            }
        }
    }

    buildTypes {
        release {
            val releaseConfig = signingConfigs.getByName("release")
            if (releaseConfig.storeFile != null) {
                signingConfig = releaseConfig
            } else {
                throw GradleException(
                    "Release signing is not configured. Provide ANDROID_KEYSTORE_PATH, ANDROID_KEYSTORE_PASSWORD, ANDROID_KEY_ALIAS, ANDROID_KEY_PASSWORD " +
                    "or set ANDROID_KEYSTORE_PROPERTIES/androidKeystoreProperties to a key.properties file outside the repository."
                )
            }
        }
    }
}

kotlin {
    compilerOptions {
        jvmTarget = org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17
    }
}

flutter {
    source = "../.."
}
