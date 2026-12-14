
#include "InventoryComponent.h"

UInventoryComponent::UInventoryComponent()
{
    PrimaryComponentTick.bCanEverTick = false;
}


void UInventoryComponent::BeginPlay()
{
    Super::BeginPlay();

    UE_LOG(LogTemp, Warning, TEXT("INVENTORY: BeginPlay ejecutado"));

    AddItem(FName(TEXT("BBQ")), 5);
    AddItem(FName(TEXT("BBQ")), 3);
    AddItem(FName(TEXT("Tomato")), 10);


    ShowInventory();

    AddItem(FName(TEXT("Tomato")), 10);

    ShowInventory();

    RemoveItem(FName("Tomato"), 3);

    ShowInventory();
}


void UInventoryComponent::AddItem(FName ItemName, int32 Quantity)
{
    if (!MyDataTable)
    {
        UE_LOG(LogTemp, Error, TEXT("INVENTORY: Data Table is NULL"));
        return;
    }

    if (Quantity <= 0)
    {
        UE_LOG(LogTemp, Warning, TEXT("INVENTORY: Invalid quantity"));
        return;
    }


    // Buscar el objeto en la Data Table

    static const FString ContextString(TEXT("AddItem"));

    FItemData* ItemData = MyDataTable->FindRow<FItemData>(
        ItemName,
        ContextString
    );

    if (!ItemData)
    {
        UE_LOG(
            LogTemp,
            Warning,
            TEXT("INVENTORY: Item %s not found in Data Table"),
            *ItemName.ToString()
        );

        return;
    }


    // Buscar el objeto en el inventario

    int32* CurrentQuantity = Inventory.Find(ItemName);

    int32 NewQuantity = Quantity;

    if (CurrentQuantity)
    {
        NewQuantity += *CurrentQuantity;
    }


    // Aplicar limite maximo

    NewQuantity = FMath::Min(NewQuantity, ItemData->MaxQuantity);


    // Guardar en el inventario

    Inventory.Add(ItemName, NewQuantity);


    UE_LOG(
        LogTemp,
        Warning,
        TEXT("INVENTORY: %s - Quantity: %d"),
        *ItemName.ToString(),
        NewQuantity
    );
}


bool UInventoryComponent::RemoveItem(FName ItemName, int32 Quantity)
{
    // 1. Comprobar que la cantidad sea valida

    if (Quantity <= 0)
    {
        UE_LOG(LogTemp, Warning, TEXT("INVENTORY: Invalid quantity"));
        return false;
    }


    // 2. Buscar el objeto en el inventario

    int32* CurrentQuantity = Inventory.Find(ItemName);

    if (!CurrentQuantity)
    {
        UE_LOG(
            LogTemp,
            Warning,
            TEXT("INVENTORY: Item %s not found"),
            *ItemName.ToString()
        );

        return false;
    }


    // 3. Comprobar que tengamos suficiente cantidad

    if (*CurrentQuantity < Quantity)
    {
        UE_LOG(
            LogTemp,
            Warning,
            TEXT("INVENTORY: Not enough %s"),
            *ItemName.ToString()
        );

        return false;
    }


    // 4. Calcular la cantidad restante

    int32 NewQuantity = *CurrentQuantity - Quantity;


    // 5. Actualizar o eliminar el objeto

    if (NewQuantity == 0)
    {
        Inventory.Remove(ItemName);

        UE_LOG(
            LogTemp,
            Warning,
            TEXT("INVENTORY: %s completely removed"),
            *ItemName.ToString()
        );
    }
    else
    {
        Inventory.Add(ItemName, NewQuantity);

        UE_LOG(
            LogTemp,
            Warning,
            TEXT("INVENTORY: %s - Quantity: %d"),
            *ItemName.ToString(),
            NewQuantity
        );
    }

    return true;
}

TMap<FName, int32> UInventoryComponent::GetInventory() const
{
    return Inventory;
}



void UInventoryComponent::ShowInventory()
{
    UE_LOG(LogTemp, Warning, TEXT("========== INVENTORY =========="));

    if (Inventory.IsEmpty())
    {
        UE_LOG(LogTemp, Warning, TEXT("Inventory is empty."));
        return;
    }

    for (const TPair<FName, int32>& Item : Inventory)
    {
        UE_LOG(
            LogTemp,
            Warning,
            TEXT("Item: %s | Quantity: %d"),
            *Item.Key.ToString(),
            Item.Value
        );
    }

    UE_LOG(LogTemp, Warning, TEXT("================================"));
}


