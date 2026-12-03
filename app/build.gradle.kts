plugins {
    id("com.android.application")
    id("org.jetbrains.kotlin.android")
}

val run = (System.getenv("GITHUB_RUN_NUMBER") ?: "1").toInt()

android {
    namespace = "com.skaterparkour.app"
    compileSdk = 34

    defaultConfig {
        applicationId = "com.skaterparkour.app"
        minSdk = 24
        targetSdk = 34
        versionCode = run
        versionName = "1.$run"
    }

    signingConfigs {
        getByName("debug") {
            storeFile = file("skaterparkour.keystore")
            storePassword = "skaterparkour"
            keyAlias = "skaterparkour"
            keyPassword = "skaterparkour"
        }
    }

    buildTypes {
        getByName("debug") {
            signingConfig = signingConfigs.getByName("debug")
        }
    }

    androidResources {
        noCompress += listOf("bin", "jpg", "msh", "ogg", "webp")
    }

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }
    kotlinOptions {
        jvmTarget = "17"
    }
}

dependencies {
    implementation("androidx.core:core-ktx:1.13.1")
    implementation("androidx.appcompat:appcompat:1.7.0")
    implementation("com.google.android.material:material:1.12.0")
    implementation("androidx.recyclerview:recyclerview:1.3.2")
}

// Skin "Clássica": se o arquivo ainda não está nos assets, tenta recuperar do histórico do git
// o player.mdl de antes da skin Tidal Ink. Se não der, o build segue normal e o jogo só mostra a skin nova.
val restoreClassicSkin = tasks.register("restoreClassicSkin") {
    doLast {
        try {
            val root = rootProject.projectDir
            val target = file("src/main/assets/g/player_classic.mdl")
            if (target.exists()) return@doLast
            val rel = "app/src/main/assets/g/player.mdl"
            fun sh(vararg a: String): String {
                val pr = ProcessBuilder(*a).directory(root).redirectErrorStream(true).start()
                val out = pr.inputStream.readBytes(); pr.waitFor(); return String(out)
            }
            sh("git", "fetch", "--depth=300", "origin", "main")
            val revs = sh("git", "log", "--format=%H", "origin/main", "--", rel).lines().filter { it.length == 40 }
            for (rev in revs.drop(1)) {
                val pr = ProcessBuilder("git", "show", "$rev:$rel").directory(root).start()
                val bytes = pr.inputStream.readBytes(); pr.waitFor()
                if (bytes.size in 3_000_000..7_500_000) { target.writeBytes(bytes); println("player_classic.mdl recuperado de $rev"); break }
            }
        } catch (e: Throwable) { println("Skin clássica não recuperada: $e") }
    }
}
tasks.matching { it.name == "preBuild" }.configureEach { dependsOn(restoreClassicSkin) }
