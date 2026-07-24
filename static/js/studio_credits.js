/* =========================================================
   LIONEX MYSTUDIO — CREDITS & PAYMENT CHECKOUT
========================================================= */

document.addEventListener(
    "DOMContentLoaded",
    () => {

        // =================================================
        // STATES
        // =================================================

        const packageState =
            document.getElementById("packageState");

        const paymentState =
            document.getElementById("paymentState");

        const verificationState =
            document.getElementById("verificationState");

        const pendingState =
            document.getElementById("pendingState");


        // =================================================
        // PACKAGE CARDS
        // =================================================

        const packageCards =
            document.querySelectorAll(".package-card");


        // =================================================
        // CHECKOUT ELEMENTS
        // =================================================

        const selectedPackageName =
            document.getElementById(
                "selectedPackageName"
            );

        const selectedCredits =
            document.getElementById(
                "selectedCredits"
            );

        const summaryPackage =
            document.getElementById(
                "summaryPackage"
            );

        const summaryAmount =
            document.getElementById(
                "summaryAmount"
            );

        const qrAmount =
            document.getElementById(
                "qrAmount"
            );

        const orderId =
            document.getElementById(
                "orderId"
            );


        // =================================================
        // VERIFICATION ELEMENTS
        // =================================================

        const verificationOrderId =
            document.getElementById(
                "verificationOrderId"
            );

        const verificationAmount =
            document.getElementById(
                "verificationAmount"
            );

        const utrInput =
            document.getElementById(
                "utrInput"
            );

        const utrError =
            document.getElementById(
                "utrError"
            );


        // =================================================
        // PENDING ELEMENTS
        // =================================================

        const pendingOrderId =
            document.getElementById(
                "pendingOrderId"
            );

        const pendingAmount =
            document.getElementById(
                "pendingAmount"
            );

        const pendingCredits =
            document.getElementById(
                "pendingCredits"
            );

        const pendingUtr =
            document.getElementById(
                "pendingUtr"
            );


        // =================================================
        // BUTTONS
        // =================================================

        const backToPackages =
            document.getElementById(
                "backToPackages"
            );

        const paymentCompletedButton =
            document.getElementById(
                "paymentCompletedButton"
            );

        const backToPayment =
            document.getElementById(
                "backToPayment"
            );

        const submitVerificationButton =
            document.getElementById(
                "submitVerificationButton"
            );


        // =================================================
        // LOCAL STATE
        // =================================================

        let selectedPackage = null;

        let orderCreationInProgress = false;

        let verificationSubmissionInProgress = false;


        // =================================================
        // SHOW STATE
        // =================================================

        function showState(state) {

            [
                packageState,
                paymentState,
                verificationState,
                pendingState

            ].forEach(element => {

                if (element) {

                    element.classList.add(
                        "hidden"
                    );

                }

            });


            if (state) {

                state.classList.remove(
                    "hidden"
                );

            }


            window.scrollTo({

                top: 0,

                behavior: "smooth"

            });

        }


        // =================================================
        // FORMAT RUPEES
        // =================================================

        function formatRupees(amount) {

            return (
                "₹" +
                Number(amount || 0)
                    .toLocaleString(
                        "en-IN"
                    )
            );

        }


        // =================================================
        // READ JSON RESPONSE SAFELY
        // =================================================

        async function readJsonResponse(
            response
        ) {

            try {

                return await response.json();

            }

            catch {

                throw new Error(
                    "Lionex returned an invalid server response."
                );

            }

        }


        // =================================================
        // CREATE REAL PAYMENT ORDER
        // =================================================

        async function createOrder(
            packageCode
        ) {

            const response =
                await fetch(

                    "/studio/api/payments/orders",

                    {

                        method: "POST",

                        headers: {

                            "Content-Type":
                                "application/json",

                            "Accept":
                                "application/json"

                        },

                        /*
                         * IMPORTANT:
                         *
                         * Backend expects:
                         *
                         * data.get("package_code")
                         *
                         * Therefore this key must remain
                         * package_code.
                         */

                        body:
                            JSON.stringify({

                                package_code:
                                    packageCode

                            })

                    }

                );


            const data =
                await readJsonResponse(
                    response
                );


            if (
                !response.ok ||
                !data.success ||
                !data.order
            ) {

                throw new Error(

                    data.error ||

                    "Unable to create payment order."

                );

            }


            return data.order;

        }


        // =================================================
        // PACKAGE SELECTION
        // =================================================

        packageCards.forEach(
            card => {

                card.addEventListener(
                    "click",
                    async event => {

                        event.preventDefault();


                        if (
                            orderCreationInProgress
                        ) {

                            return;

                        }


                        const packageCode =
                            card.dataset.package;


                        if (!packageCode) {

                            console.error(
                                "Package card has no package code."
                            );

                            return;

                        }


                        orderCreationInProgress =
                            true;


                        // Disable all package cards while
                        // the server creates the order.

                        packageCards.forEach(
                            item => {

                                item.disabled = true;

                            }
                        );


                        card.classList.add(
                            "loading"
                        );


                        try {

                            console.log(
                                "Creating Lionex payment order:",
                                packageCode
                            );


                            // =================================
                            // CREATE SERVER ORDER
                            // =================================

                            const order =
                                await createOrder(
                                    packageCode
                                );


                            console.log(
                                "Lionex payment order created:",
                                order
                            );


                            // =================================
                            // SERVER RESPONSE IS AUTHORITATIVE
                            // =================================

                            selectedPackage = {

                                id:
                                    order.package_code,

                                name:
                                    order.package_name,

                                price:
                                    Number(
                                        order.amount_rupees
                                    ),

                                amountPaise:
                                    Number(
                                        order.amount_paise
                                    ),

                                credits:
                                    Number(
                                        order.credits
                                    ),

                                orderId:
                                    order.order_code,

                                status:
                                    order.status

                            };


                            // =================================
                            // UPDATE CHECKOUT UI
                            // =================================

                            if (
                                selectedPackageName
                            ) {

                                selectedPackageName.textContent =
                                    selectedPackage.name;

                            }


                            if (
                                selectedCredits
                            ) {

                                selectedCredits.textContent =

                                    selectedPackage
                                        .credits
                                        .toLocaleString(
                                            "en-IN"
                                        )

                                    + " credits";

                            }


                            if (
                                summaryPackage
                            ) {

                                summaryPackage.textContent =
                                    selectedPackage.name;

                            }


                            if (
                                summaryAmount
                            ) {

                                summaryAmount.textContent =
                                    formatRupees(
                                        selectedPackage.price
                                    );

                            }


                            if (
                                qrAmount
                            ) {

                                qrAmount.textContent =
                                    formatRupees(
                                        selectedPackage.price
                                    );

                            }


                            if (
                                orderId
                            ) {

                                orderId.textContent =
                                    selectedPackage.orderId;

                            }


                            // =================================
                            // OPEN PAYMENT SCREEN
                            // =================================

                            showState(
                                paymentState
                            );

                        }

                        catch (error) {

                            console.error(
                                "Payment order error:",
                                error
                            );


                            alert(

                                error.message ||

                                "Unable to start checkout."

                            );

                        }

                        finally {

                            orderCreationInProgress =
                                false;


                            card.classList.remove(
                                "loading"
                            );


                            packageCards.forEach(
                                item => {

                                    item.disabled =
                                        false;

                                }
                            );

                        }

                    }
                );

            }
        );


        // =================================================
        // BACK TO PACKAGES
        // =================================================

        backToPackages
            ?.addEventListener(
                "click",
                event => {

                    event.preventDefault();


                    /*
                     * Existing server order remains stored
                     * with status "created".
                     *
                     * Abandoned-order cleanup can be added
                     * later without affecting checkout.
                     */

                    selectedPackage =
                        null;


                    if (utrInput) {

                        utrInput.value =
                            "";

                    }


                    utrError
                        ?.classList.add(
                            "hidden"
                        );


                    showState(
                        packageState
                    );

                }
            );


        // =================================================
        // USER SAYS PAYMENT IS COMPLETE
        // =================================================

        paymentCompletedButton
            ?.addEventListener(
                "click",
                event => {

                    event.preventDefault();


                    if (
                        !selectedPackage
                    ) {

                        alert(
                            "No active payment order."
                        );


                        showState(
                            packageState
                        );


                        return;

                    }


                    if (
                        verificationOrderId
                    ) {

                        verificationOrderId.textContent =
                            selectedPackage.orderId;

                    }


                    if (
                        verificationAmount
                    ) {

                        verificationAmount.textContent =
                            formatRupees(
                                selectedPackage.price
                            );

                    }


                    showState(
                        verificationState
                    );


                    setTimeout(
                        () => {

                            utrInput?.focus();

                        },
                        250
                    );

                }
            );


        // =================================================
        // BACK TO PAYMENT QR
        // =================================================

        backToPayment
            ?.addEventListener(
                "click",
                event => {

                    event.preventDefault();


                    if (
                        !selectedPackage
                    ) {

                        showState(
                            packageState
                        );


                        return;

                    }


                    showState(
                        paymentState
                    );

                }
            );


        // =================================================
        // UTR INPUT
        // =================================================

        utrInput
            ?.addEventListener(
                "input",
                () => {

                    utrError
                        ?.classList.add(
                            "hidden"
                        );

                }
            );


        // =================================================
        // SUBMIT PAYMENT FOR MANUAL VERIFICATION
        // =================================================

        submitVerificationButton
            ?.addEventListener(
                "click",
                async event => {

                    event.preventDefault();


                    if (
                        !selectedPackage
                    ) {

                        alert(
                            "No active payment order."
                        );


                        showState(
                            packageState
                        );


                        return;

                    }


                    if (
                        verificationSubmissionInProgress
                    ) {

                        return;

                    }


                    const utr =
                        (
                            utrInput?.value ||
                            ""
                        )
                        .trim();


                    if (
                        utr.length < 6
                    ) {

                        utrError
                            ?.classList.remove(
                                "hidden"
                            );


                        utrInput?.focus();


                        return;

                    }


                    utrError
                        ?.classList.add(
                            "hidden"
                        );


                    verificationSubmissionInProgress =
                        true;


                    submitVerificationButton.disabled =
                        true;


                    const originalButtonHTML =
                        submitVerificationButton
                            .innerHTML;


                    submitVerificationButton.innerHTML =
                        `
                            <i class="fa-solid fa-spinner fa-spin"></i>
                            Submitting...
                        `;


                    try {

                        // =================================
                        // SUBMIT UTR TO BACKEND
                        // =================================

                        const response =
                            await fetch(

                                `/studio/api/payments/${
                                    encodeURIComponent(
                                        selectedPackage.orderId
                                    )
                                }/submit`,

                                {

                                    method:
                                        "POST",

                                    headers: {

                                        "Content-Type":
                                            "application/json",

                                        "Accept":
                                            "application/json"

                                    },

                                    body:
                                        JSON.stringify({

                                            utr:
                                                utr

                                        })

                                }

                            );


                        const data =
                            await readJsonResponse(
                                response
                            );


                        if (
                            !response.ok ||
                            !data.success ||
                            !data.order
                        ) {

                            throw new Error(

                                data.error ||

                                "Unable to submit payment."

                            );

                        }


                        // =================================
                        // CONFIRMED SERVER ORDER
                        // =================================

                        const submittedOrder =
                            data.order;


                        selectedPackage.status =
                            submittedOrder.status;


                        // =================================
                        // POPULATE PENDING SCREEN
                        // =================================

                        if (
                            pendingOrderId
                        ) {

                            pendingOrderId.textContent =
                                submittedOrder.order_code;

                        }


                        if (
                            pendingAmount
                        ) {

                            pendingAmount.textContent =
                                formatRupees(
                                    submittedOrder.amount_rupees
                                );

                        }


                        if (
                            pendingCredits
                        ) {

                            pendingCredits.textContent =

                                Number(
                                    submittedOrder.credits
                                )
                                .toLocaleString(
                                    "en-IN"
                                );

                        }


                        if (
                            pendingUtr
                        ) {

                            pendingUtr.textContent =
                                submittedOrder.utr;

                        }


                        // =================================
                        // SHOW PAYMENT SUBMITTED
                        // =================================

                        showState(
                            pendingState
                        );

                    }

                    catch (error) {

                        console.error(
                            "Payment submission error:",
                            error
                        );


                        alert(

                            error.message ||

                            "Unable to submit payment for verification."

                        );

                    }

                    finally {

                        verificationSubmissionInProgress =
                            false;


                        submitVerificationButton.disabled =
                            false;


                        submitVerificationButton.innerHTML =
                            originalButtonHTML;

                    }

                }
            );


        // =================================================
        // INITIAL STATE
        // =================================================

        /*
         * Do not forcibly switch screens if HTML already
         * controls initial visibility.
         *
         * Only ensure package state exists.
         */

        if (!packageState) {

            console.error(
                "MyStudio credits initialization failed: packageState missing."
            );

        }


        if (
            packageCards.length === 0
        ) {

            console.error(
                "MyStudio credits initialization failed: no package cards found."
            );

        }


        console.log(
            `MyStudio Credits initialized — ${packageCards.length} packages ready.`
        );

    }
);
