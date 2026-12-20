
#include "InventoryComponent.h"


UInventoryComponent::UInventoryComponent()
{
    PrimaryComponentTick.bCanEverTick = false;
}


// BEGIN PLAY

void UInventoryComponent::BeginPlay()
{
    Super::BeginPlay();

    UE_LOG(LogTemp, Warning, TEXT("INVENTORY: BeginPlay ejecutado"));

    AddItem(FName(TEXT("BBQPizza")), 5);
    AddItem(FName(TEXT("BBQ")), 3);
    AddItem(FName(TEXT("Tomato")), 10);


    ShowInventory();

    AddItem(FName(TEXT("Tomato")), 10);

    ShowInventory();

    RemoveItem(FName("Tomato"), 3);

    ShowInventory();
}


// ADD ITEM

void UInventoryComponent::AddItem(FName ItemName, int32 Quantity)
{
    // 1. Initial checks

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


    // 2. Find item in Data Table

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


    // 3. Get maximum stack quantity

    int32 MaxQuantity = ItemData->MaxQuantity;

    if (MaxQuantity <= 0)
    {
        UE_LOG(LogTemp, Error, TEXT("INVENTORY: Invalid MaxQuantity"));
        return;
    }


    // 4. Set remaining quantity

    int32 RemainingQuantity = Quantity;


    // 5. Get existing stack IDs and sort them

    TArray<int32> StackIDs;

    Inventory.GenerateKeyArray(StackIDs);

    StackIDs.Sort();


    // 6. Fill existing stacks

    for (int32 StackID : StackIDs)
    {
        FInventoryStack* Stack = Inventory.Find(StackID);

        if (!Stack)
        {
            continue;
        }

        if (Stack->ItemName == ItemName &&
            Stack->Quantity < MaxQuantity)
        {
            int32 AvailableSpace = MaxQuantity - Stack->Quantity;

            int32 AmountToAdd = FMath::Min(
                RemainingQuantity,
                AvailableSpace
            );

            Stack->Quantity += AmountToAdd;

            RemainingQuantity -= AmountToAdd;

            if (RemainingQuantity <= 0)
            {
                break;
            }
        }
    }


    // 7. Create new stacks if necessary

    while (RemainingQuantity > 0)
    {
        // Find an unused ID

        while (Inventory.Contains(NextStackID))
        {
            NextStackID++;
        }


        // Create new stack

        FInventoryStack NewStack;

        NewStack.ItemName = ItemName;

        NewStack.Quantity = FMath::Min(
            RemainingQuantity,
            MaxQuantity
        );


        // Add stack to inventory

        Inventory.Add(NextStackID, NewStack);


        UE_LOG(
            LogTemp,
            Warning,
            TEXT("INVENTORY: Created stack ID %d | %s | Quantity: %d"),
            NextStackID,
            *ItemName.ToString(),
            NewStack.Quantity
        );


        // Update remaining quantity and ID

        RemainingQuantity -= NewStack.Quantity;

        NextStackID++;
    }


    UE_LOG(
        LogTemp,
        Warning,
        TEXT("INVENTORY: Added %d x %s"),
        Quantity,
        *ItemName.ToString()
    );


    // 8. Notify inventory change

    OnInventoryChanged.Broadcast();
}


// REMOVE ITEM

bool UInventoryComponent::RemoveItem(FName ItemName, int32 Quantity)
{
    // 1. Validate quantity

    if (Quantity <= 0)
    {
        UE_LOG(LogTemp, Warning, TEXT("INVENTORY: Invalid quantity"));
        return false;
    }


    // 2. Calculate total quantity across all stacks

    int64 TotalQuantity = 0;

    for (const TPair<int32, FInventoryStack>& Pair : Inventory)
    {
        if (Pair.Value.ItemName == ItemName)
        {
            TotalQuantity += Pair.Value.Quantity;
        }
    }


    // 3. Check if we have enough items

    if (TotalQuantity < Quantity)
    {
        UE_LOG(
            LogTemp,
            Warning,
            TEXT("INVENTORY: Not enough %s"),
            *ItemName.ToString()
        );

        return false;
    }


    // 4. Get and sort stack IDs

    TArray<int32> StackIDs;

    Inventory.GenerateKeyArray(StackIDs);

    StackIDs.Sort();


    // 5. Remove items from existing stacks

    int32 RemainingQuantity = Quantity;

    for (int32 StackID : StackIDs)
    {
        if (RemainingQuantity <= 0)
        {
            break;
        }

        FInventoryStack* Stack = Inventory.Find(StackID);

        if (!Stack || Stack->ItemName != ItemName)
        {
            continue;
        }


        // If the entire stack must be removed

        if (Stack->Quantity <= RemainingQuantity)
        {
            RemainingQuantity -= Stack->Quantity;

            Inventory.Remove(StackID);

            UE_LOG(
                LogTemp,
                Warning,
                TEXT("INVENTORY: Removed stack ID %d"),
                StackID
            );
        }
        else
        {
            // Otherwise, reduce its quantity

            Stack->Quantity -= RemainingQuantity;

            RemainingQuantity = 0;
        }
    }


    UE_LOG(
        LogTemp,
        Warning,
        TEXT("INVENTORY: Removed %d x %s"),
        Quantity,
        *ItemName.ToString()
    );


    // 6. Notify inventory change

    OnInventoryChanged.Broadcast();

    return true;
}


// GET INVENTORY

TMap<int32, FInventoryStack> UInventoryComponent::GetInventory() const
{
    return Inventory;
}


// GET ITEM QUANTITY

int32 UInventoryComponent::GetItemQuantity(FName ItemName) const
{
    int64 TotalQuantity = 0;

    for (const TPair<int32, FInventoryStack>& Pair : Inventory)
    {
        if (Pair.Value.ItemName == ItemName)
        {
            TotalQuantity += Pair.Value.Quantity;
        }
    }

    return static_cast<int32>(
        FMath::Min(TotalQuantity, static_cast<int64>(MAX_int32))
        );
}


// GET STACK BY ID

FInventoryStack UInventoryComponent::GetStackByID(int32 StackID) const
{
    const FInventoryStack* Stack = Inventory.Find(StackID);

    if (Stack)
    {
        return *Stack;
    }

    return FInventoryStack();
}

// GET ITEM PRICE

int32 UInventoryComponent::GetItemPrice(FName ItemName) const
{
    // Check Data Table

    if (!MyDataTable)
    {
        UE_LOG(LogTemp, Error, TEXT("INVENTORY: Data Table is NULL"));
        return -1;
    }


    // Find item in Data Table

    static const FString ContextString(TEXT("GetItemPrice"));

    const FItemData* ItemData = MyDataTable->FindRow<FItemData>(
        ItemName,
        ContextString
    );


    // Check if item exists

    if (!ItemData)
    {
        UE_LOG(
            LogTemp,
            Warning,
            TEXT("INVENTORY: Item %s not found"),
            *ItemName.ToString()
        );

        return -1;
    }


    // Return item price

    return ItemData->Price;
}


// SHOW INVENTORY

void UInventoryComponent::ShowInventory()
{
    UE_LOG(LogTemp, Warning, TEXT("========== INVENTORY =========="));

    if (Inventory.IsEmpty())
    {
        UE_LOG(LogTemp, Warning, TEXT("Inventory is empty."));
        UE_LOG(LogTemp, Warning, TEXT("================================"));
        return;
    }


    // Sort IDs for easier reading

    TArray<int32> StackIDs;

    Inventory.GenerateKeyArray(StackIDs);

    StackIDs.Sort();


    // Print every stack

    for (int32 StackID : StackIDs)
    {
        const FInventoryStack* Stack = Inventory.Find(StackID);

        if (!Stack)
        {
            continue;
        }

        UE_LOG(
            LogTemp,
            Warning,
            TEXT("ID: %d | Item: %s | Quantity: %d"),
            StackID,
            *Stack->ItemName.ToString(),
            Stack->Quantity
        );
    }

    UE_LOG(LogTemp, Warning, TEXT("================================"));
}
