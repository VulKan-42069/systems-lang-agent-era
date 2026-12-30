$ErrorActionPreference = "Stop"
Set-Location "G:\ANTIGRAVITY\Systems-Lang-Study"
. .\scripts\env.ps1

$d = ".\.cache\smoke"
New-Item -ItemType Directory -Force -Path $d | Out-Null

@'
#include <iostream>
int main() { std::cout << "CPP_OK" << std::endl; return 0; }
'@ | Set-Content -Encoding utf8NoBOM "$d\t.cpp"
clang++ -std=c++23 -O3 "$d\t.cpp" -o "$d\t_cpp.exe"
& "$d\t_cpp.exe"

@'
public class T {
    public static void main(String[] args) {
        System.out.println("JAVA_OK");
    }
}
'@ | Set-Content -Encoding utf8NoBOM "$d\T.java"
javac "$d\T.java"
java -cp "$d" T

@'
fn main() {
    println!("RUST_OK");
}
'@ | Set-Content -Encoding utf8NoBOM "$d\t.rs"
rustc -O "$d\t.rs" -o "$d\t_rs.exe"
& "$d\t_rs.exe"

@'
pub fn main() fails { std.sys.IoError } {
    provide { std.sys.Host } {
        std.sys.Stdio.write_out("BLOOD_OK\n")?
    }
}
'@ | Set-Content -Encoding utf8NoBOM "$d\t.blood"
blood run --release "$d\t.blood"
