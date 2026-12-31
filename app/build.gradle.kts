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

// v108: o mapa da casa (casa.binz + CasaDados.kt) é gerado dos scripts em tools/casa antes de compilar,
// para o APK nunca sair com geometria velha e física nova.
val gerarMapa = tasks.register<Exec>("gerarMapa") {
    workingDir = rootProject.projectDir
    commandLine("sh", "-c",
        "set -eu; " +
        "if ! command -v python3 >/dev/null 2>&1; then echo 'python3 nao encontrado: nao e seguro compilar com mapa possivelmente desatualizado' >&2; exit 1; fi; " +
        "python3 -c 'import numpy' 2>/dev/null || { " +
        "if ! command -v pip3 >/dev/null 2>&1; then echo 'numpy ausente e pip3 nao encontrado' >&2; exit 1; fi; " +
        "pip3 install --quiet numpy; python3 -c 'import numpy'; }; " +
        "python3 tools/casa/gen_casa.py; " +
        // v171: o gerador acima escreve o casa.binz no formato antigo (65 chunks, sem LOD); o otimizador o reparte em chunks
        // pequenos e gera os níveis de detalhe. Sem este passo o APK sairia lento (era o que acontecia na v169/v170).
        "python3 tools/casa/otimiza_casa.py app/src/main/assets/g/casa.binz app/src/main/assets/g/casa.opt.tmp 3000 14 lod; " +
        "mv -f app/src/main/assets/g/casa.opt.tmp app/src/main/assets/g/casa.binz; " +
        "python3 tools/casa/ilha_flutuante.py app/src/main/assets/g/casa.binz app/src/main/assets/g/ilhaf.binz; " +
        // v-lag: os jardins viram malha indexada com níveis de detalhe
        "python3 tools/casa/jardins_lod.py app/src/main/assets/g/jardins.bin; " +
        // floresta: gerada do script a cada build (o floresta.bin não precisa mais vir dentro do ZIP)
        "python3 -c 'import numpy, PIL, scipy' 2>/dev/null || pip3 install --quiet numpy pillow scipy || " +
        "pip3 install --quiet --break-system-packages numpy pillow scipy; " +
        "python3 tools/casa/floresta.py app/src/main/assets/g; " +
        // floresta: níveis de detalhe (o miúdo não some mais ao longe)
        "python3 tools/casa/floresta_lod.py app/src/main/assets/g/floresta.bin; " +
        "rm -f app/src/main/assets/g/casa.bin app/src/main/assets/g/casa.bin.gz")
}
tasks.named("preBuild") { dependsOn(gerarMapa) }
