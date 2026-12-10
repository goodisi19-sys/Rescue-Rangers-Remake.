# Сборка Android ARM64

Для сборки нужны JDK 17, Python 3, Android Platform 35, Build Tools 35.0.0, NDK 27.2.12479018 и скомпилированный ARM64 Nestopia. Точный коммит ядра и команда сборки указаны в [workflow](../.github/workflows/rom-tools.yml).

`bash android-nes/build.sh CORE OUT` создаёт APK для проверки Android-оболочки. Сборка использует временную отладочную подпись. Проверка содержимого отклоняет частные игровые файлы.

`bash android-nes/build.sh CORE PRIVATE_OUT CLASSIC_NES EXPANSION_NES` собирает локальный APK с двумя картриджами. Для `PRIVATE_OUT` используйте отдельный приватный каталог. Укажите путь к постоянному хранилищу в `RESCUE_SIGNING_KEYSTORE`, псевдоним в `RESCUE_SIGNING_ALIAS` и пароль через `RESCUE_SIGNING_STORE_PASSWORD`. Если пароль ключа отличается от пароля хранилища, задайте `RESCUE_SIGNING_KEY_PASSWORD`. Используйте ту же пару ключа и сертификата для каждого обновления личной сборки. Храните резервную копию ключа в защищённом месте. Хранилище, пароли, картриджи и полученный APK держите вне репозитория и артефактов CI.
