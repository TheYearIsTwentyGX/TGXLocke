# Required by the release build type. kotlinx.serialization and Compose ship their own
# consumer rules; nothing in this app looks a class up by name.
-keepattributes SourceFile,LineNumberTable
-renamesourcefileattribute SourceFile
