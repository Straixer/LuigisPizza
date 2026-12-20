
#pragma once

#include "CoreMinimal.h"
#include "Components/ActorComponent.h"
#include "Engine/DataTable.h"
#include "UpgradesManagerComponent.generated.h"


// ENUMS

UENUM(BlueprintType)
enum class EUpgradeType : uint8
{
    PizzaUnlock,
    VehicleStat,
    VehicleUnlock
};

UENUM(BlueprintType)
enum class EVehicleUpgradeType : uint8
{
    None,
    Speed,
    Handling
};


// UPGRADE DATA

USTRUCT(BlueprintType)
struct FUpgradeData : public FTableRowBase
{
    GENERATED_BODY()

    // GENERAL DATA

    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    FText DisplayName;

    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    FText Description;

    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    int32 Price = 0;

    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    EUpgradeType UpgradeType = EUpgradeType::PizzaUnlock;


    // REQUIREMENTS

    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    TArray<FName> RequiredUpgradeIDs;


    // PIZZA UNLOCK

    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    TArray<FName> UnlockedPizzaIDs;

    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    TArray<FName> UnlockedItemIDs;


    // VEHICLE UPGRADE

    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    EVehicleUpgradeType VehicleUpgradeType = EVehicleUpgradeType::None;

    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    float EffectValue = 0.0f;


    // VEHICLE UNLOCK

    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    FName VehicleID;


    // PURCHASE LIMIT
    // 0 = Unlimited

    UPROPERTY(EditAnywhere, BlueprintReadOnly)
    int32 MaxPurchases = 1;
};


// DELEGATES

DECLARE_DYNAMIC_MULTICAST_DELEGATE_TwoParams(
    FOnUpgradePurchased,
    FName, UpgradeID,
    int32, PurchaseCount
);

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(
    FOnPizzaUnlocked,
    FName,
    PizzaID
);

DECLARE_DYNAMIC_MULTICAST_DELEGATE_FourParams(
    FOnVehicleUpgradePurchased,
    FName, UpgradeID,
    EVehicleUpgradeType, UpgradeType,
    float, EffectValue,
    int32, PurchaseCount
);

DECLARE_DYNAMIC_MULTICAST_DELEGATE_OneParam(
    FOnVehicleUnlocked,
    FName,
    VehicleID
);


// UPGRADE MANAGER COMPONENT

UCLASS(ClassGroup = (Custom), meta = (BlueprintSpawnableComponent))
class LUIGIS_PIZZA_API UUpgradesManagerComponent : public UActorComponent
{
    GENERATED_BODY()

public:

    UUpgradesManagerComponent();


protected:

    virtual void BeginPlay() override;


public:

    // DATA TABLE

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Upgrades")
    TObjectPtr<UDataTable> UpgradeDataTable;


    // STARTING CONTENT

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Upgrades|Starting Content")
    TArray<FName> StartingUnlockedPizzaIDs;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Upgrades|Starting Content")
    TArray<FName> StartingUnlockedItemIDs;

    UPROPERTY(EditDefaultsOnly, BlueprintReadOnly, Category = "Upgrades|Starting Content")
    TArray<FName> StartingUnlockedVehicleIDs;


    // DATA FUNCTIONS

    UFUNCTION(BlueprintCallable, Category = "Upgrades")
    TArray<FName> GetAllUpgradeIDs() const;

    UFUNCTION(BlueprintCallable, Category = "Upgrades")
    bool GetUpgradeData(FName UpgradeID, FUpgradeData& OutData) const;


    // PURCHASE FUNCTIONS

    UFUNCTION(BlueprintCallable, Category = "Upgrades")
    bool CanPurchaseUpgrade(FName UpgradeID, FText& OutReason) const;

    UFUNCTION(BlueprintCallable, Category = "Upgrades")
    bool PurchaseUpgrade(FName UpgradeID, FText& OutReason);


    // PURCHASE STATUS

    UFUNCTION(BlueprintCallable, Category = "Upgrades")
    bool HasPurchasedUpgrade(FName UpgradeID) const;

    UFUNCTION(BlueprintCallable, Category = "Upgrades")
    int32 GetUpgradePurchaseCount(FName UpgradeID) const;


    // PIZZAS

    UFUNCTION(BlueprintCallable, Category = "Upgrades")
    TArray<FName> GetUnlockedPizzas() const;

    UFUNCTION(BlueprintCallable, Category = "Upgrades")
    bool IsPizzaUnlocked(FName PizzaID) const;


    // ITEMS

    UFUNCTION(BlueprintCallable, Category = "Upgrades")
    TArray<FName> GetUnlockedItemIDs() const;

    UFUNCTION(BlueprintCallable, Category = "Upgrades")
    bool IsItemUnlocked(FName ItemID) const;


    // VEHICLES

    UFUNCTION(BlueprintCallable, Category = "Upgrades")
    TArray<FName> GetUnlockedVehicleIDs() const;

    UFUNCTION(BlueprintCallable, Category = "Upgrades")
    bool IsVehicleUnlocked(FName VehicleID) const;

    UFUNCTION(BlueprintCallable, Category = "Upgrades")
    float GetVehicleUpgradeTotal(EVehicleUpgradeType UpgradeType) const;


    // EVENTS

    UPROPERTY(BlueprintAssignable, Category = "Upgrades|Events")
    FOnUpgradePurchased OnUpgradePurchased;

    UPROPERTY(BlueprintAssignable, Category = "Upgrades|Events")
    FOnPizzaUnlocked OnPizzaUnlocked;

    UPROPERTY(BlueprintAssignable, Category = "Upgrades|Events")
    FOnVehicleUpgradePurchased OnVehicleUpgradePurchased;

    UPROPERTY(BlueprintAssignable, Category = "Upgrades|Events")
    FOnVehicleUnlocked OnVehicleUnlocked;


private:

    // PURCHASE COUNTS

    UPROPERTY()
    TMap<FName, int32> UpgradePurchaseCounts;


    // UNLOCKED CONTENT

    UPROPERTY()
    TSet<FName> UnlockedPizzaIDs;

    UPROPERTY()
    TSet<FName> UnlockedItemIDs;

    UPROPERTY()
    TSet<FName> UnlockedVehicleIDs;
};
