from aurora.repositories import banco


def main() -> None:
    banco.restaurar()
    print("Reservas e visitantes restaurados a partir de dados/.")


if __name__ == "__main__":
    main()
