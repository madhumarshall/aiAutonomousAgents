package com.example;


import java.util.List;

public final class App {
    private App() {}

    public static List<String> names() {
        return List.of("foundry");
    }

    public static void main(String[] args) {
        System.out.println(names());
    }
}
