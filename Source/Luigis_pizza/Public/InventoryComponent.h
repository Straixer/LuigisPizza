
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Engine/DataTable.h"
#include "InventoryComponent.generated.h"


// ENUMS

UENUM(BlueprintType)
enum class ECategory : uint8
{
    Fuel,
    Ingredient,
    Pizza
};

UENUM(BlueprintType)
enum class EItemType : uint8
{
    Tomato,
    FuelCan,
    BBQ,
    BBQPizza,
    Cheese,
    Dough,
    PepperoniPizza,
    Pepperoni,
    Margherita,
    BlueCheese,
    Truffle,
    FourCheese,
    GourmetPizza
};


// DATA TABLE STRUCT

USTRUCT(BlueprintType)
struct FItemData : public FTableRowBase
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite)
    ECategory Category = ECategory::Ingredient;

    UPROPERTY(EditAnywhere, BlueprintReadWrite)
    int32 MaxQuantity = 1;

    UPROPERTY(EditAnywhere, BlueprintReadWrite)
    int32 Price = 0;

    UPROPERTY(EditAnywhere, BlueprintReadWrite)
    EItemType Type = EItemType::Tomato;
};


// INVENTORY STACK STRUCT

USTRUCT(BlueprintType)
struct FInventoryStack
{
    GENERATED_BODY()

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Inventory")
    FName ItemName = NAME_None;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Inventory")
    int32 Quantity = 0;
};


// INVENTORY CHANGED DELEGATE

DECLARE_DYNAMIC_MULTICAST_DELEGATE(FOnInventoryChanged);


// INVENTORY COMPONENT

UCLASS(ClassGroup = (Custom), meta = (BlueprintSpawnableComponent))
class LUIGIS_PIZZA_API UInventoryComponent : public UActorComponent
{
    GENERATED_BODY()

public:

    UInventoryComponent();

    virtual void BeginPlay() override;


    // ADD ITEM

    UFUNCTION(BlueprintCallable, Category = "Inventory")
    void AddItem(FName ItemName, int32 Quantity);


    // REMOVE ITEM

    UFUNCTION(BlueprintCallable, Category = "Inventory")
    bool RemoveItem(FName ItemName, int32 Quantity);


    // SHOW INVENTORY

    UFUNCTION(BlueprintCallable, Category = "Inventory")
    void ShowInventory();


    // GET INVENTORY

    UFUNCTION(BlueprintPure, Category = "Inventory")
    TMap<int32, FInventoryStack> GetInventory() const;


    // GET TOTAL ITEM QUANTITY

    UFUNCTION(BlueprintPure, Category = "Inventory")
    int32 GetItemQuantity(FName ItemName) const;


    // GET STACK BY ID

    UFUNCTION(BlueprintPure, Category = "Inventory")
    FInventoryStack GetStackByID(int32 StackID) const;


    // INVENTORY CHANGED EVENT

    UPROPERTY(BlueprintAssignable, Category = "Inventory")
    FOnInventoryChanged OnInventoryChanged;


    // DATA TABLE

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Inventory")
    TObjectPtr<UDataTable> MyDataTable;


    // INVENTORY MAP

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Inventory")
    TMap<int32, FInventoryStack> Inventory;

    // GET ITEM PRICE

    UFUNCTION(BlueprintPure, Category = "Inventory")
    int32 GetItemPrice(FName ItemName) const;


private:

    // ID used to create new stacks

    int32 NextStackID = 1;
};
