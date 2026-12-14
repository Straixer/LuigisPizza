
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
    Cheese,
    Dough,
    PepperoniPizza,
    Pepperoni,
    Margherita

};


// DATA TABLE STRUCT

USTRUCT(BlueprintType)
struct FItemData : public FTableRowBase
{
    GENERATED_BODY()

    UPROPERTY(EditAnywhere, BlueprintReadWrite)
    ECategory Category;

    UPROPERTY(EditAnywhere, BlueprintReadWrite)
    int32 MaxQuantity = 0;

    UPROPERTY(EditAnywhere, BlueprintReadWrite)
    int32 Price = 0;

    UPROPERTY(EditAnywhere, BlueprintReadWrite)
    EItemType Type;
};


// INVENTORY COMPONENT

UCLASS(ClassGroup = (Custom), meta = (BlueprintSpawnableComponent))
class LUIGIS_PIZZA_API UInventoryComponent : public UActorComponent
{
    GENERATED_BODY()

public:

    UInventoryComponent();  

    virtual void BeginPlay() override;

    UFUNCTION(BlueprintCallable, Category = "Inventory")
    void AddItem(FName ItemName, int32 Quantity);

    UFUNCTION(BlueprintCallable, Category = "Inventory")
    void ShowInventory();

    UFUNCTION(BlueprintCallable, Category = "Inventory")
    bool RemoveItem(FName ItemName, int32 Quantity);

    UFUNCTION(BlueprintPure, Category = "Inventory")
    TMap<FName, int32> GetInventory() const;

    UPROPERTY(EditAnywhere, BlueprintReadOnly, Category = "Inventory")
    TObjectPtr<UDataTable> MyDataTable;

    UPROPERTY(VisibleAnywhere, BlueprintReadOnly, Category = "Inventory")
    TMap<FName, int32> Inventory;
};
